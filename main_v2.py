import asyncio
import inspect
import json
import os
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

import aiohttp
from dotenv import load_dotenv
from centrifuge import (
    Client,
    ClientEventHandler,
    ConnectedContext,
    ConnectingContext,
    DisconnectedContext,
    SubscriptionEventHandler,
    PublicationContext,
)

from rules import match_any_rule

load_dotenv()

LIS_API_KEY = os.getenv("LIS_API_KEY")
LIS_USER_ID = os.getenv("LIS_USER_ID")
STEAM_PARTNER = os.getenv("STEAM_PARTNER")
STEAM_TOKEN = os.getenv("STEAM_TOKEN")

if not LIS_API_KEY:
    raise RuntimeError("LIS_API_KEY is missing in .env")
if not LIS_USER_ID:
    raise RuntimeError("LIS_USER_ID is missing in .env")

WS_ADDR = "wss://ws.lis-skins.com/connection/websocket"
WS_TOKEN_URL = "https://api.lis-skins.com/v1/user/get-ws-token"
BUY_URL = "https://api.lis-skins.com/v1/market/buy"

MARKET_CHANNEL = "public:obtained-skins"
PURCHASE_CHANNEL = f"private:purchase-skins#{LIS_USER_ID}"

LOG_FILE = os.getenv("LOG_FILE", "events_matched.jsonl")
PURCHASE_LOG_FILE = os.getenv("PURCHASE_LOG_FILE", "purchase_events.jsonl")
BUY_ATTEMPTS_LOG_FILE = os.getenv("BUY_ATTEMPTS_LOG_FILE", "buy_attempts.jsonl")

PROCESSED_IDS_FILE = os.getenv("PROCESSED_IDS_FILE", "processed_ids.json")
BOUGHT_ITEM_IDS_FILE = os.getenv("BOUGHT_ITEM_IDS_FILE", "bought_item_ids.json")
RULE_BUY_COUNTS_FILE = os.getenv("RULE_BUY_COUNTS_FILE", "rule_buy_counts.json")

MOSCOW_TZ = timezone(timedelta(hours=3))

ACTIVE_SESSION_ID: int | None = None
STATE_DIRTY = False

# In-memory state
PROCESSED_IDS: set[int] = set()
BOUGHT_ITEM_IDS: set[int] = set()
RULE_BUY_COUNTS: dict[str, int] = {}
RULE_INFLIGHT_COUNTS: dict[str, int] = {}

# Fast runtime-only state
SEEN_RECENT: dict[int, float] = {}
INFLIGHT_BUY_IDS: set[int] = set()

# Queues
BUY_QUEUE: asyncio.PriorityQueue = asyncio.PriorityQueue()
LOG_QUEUE: asyncio.Queue = asyncio.Queue()

RECENT_TTL_SECONDS = 120
STATE_SAVE_INTERVAL_SECONDS = 5
RECONNECT_DELAY_SECONDS = 3
BUY_WORKER_COUNT = 1


def now_utc_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def now_local_str() -> str:
    return datetime.now(MOSCOW_TZ).strftime("%Y-%m-%d %H:%M:%S")


def mark_state_dirty() -> None:
    global STATE_DIRTY
    STATE_DIRTY = True


def load_json_ids(file_path: str) -> set[int]:
    path = Path(file_path)
    if not path.exists():
        return set()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            out = set()
            for x in data:
                try:
                    out.add(int(x))
                except Exception:
                    pass
            return out
    except Exception:
        pass

    return set()


def save_json_ids(file_path: str, values: set[int]) -> None:
    Path(file_path).write_text(
        json.dumps(sorted(values), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_rule_buy_counts(file_path: str) -> dict[str, int]:
    path = Path(file_path)
    if not path.exists():
        return {}

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            out = {}
            for k, v in data.items():
                try:
                    out[str(k)] = int(v)
                except Exception:
                    pass
            return out
    except Exception:
        pass

    return {}


def save_rule_buy_counts(file_path: str, counts: dict[str, int]) -> None:
    Path(file_path).write_text(
        json.dumps(counts, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_state() -> None:
    global PROCESSED_IDS, BOUGHT_ITEM_IDS, RULE_BUY_COUNTS
    PROCESSED_IDS = load_json_ids(PROCESSED_IDS_FILE)
    BOUGHT_ITEM_IDS = load_json_ids(BOUGHT_ITEM_IDS_FILE)
    RULE_BUY_COUNTS = load_rule_buy_counts(RULE_BUY_COUNTS_FILE)


def save_state() -> None:
    save_json_ids(PROCESSED_IDS_FILE, PROCESSED_IDS)
    save_json_ids(BOUGHT_ITEM_IDS_FILE, BOUGHT_ITEM_IDS)
    save_rule_buy_counts(RULE_BUY_COUNTS_FILE, RULE_BUY_COUNTS)


def is_session_active(session_id: int) -> bool:
    return session_id == ACTIVE_SESSION_ID


def make_custom_id(item_id: int) -> str:
    return f"lis_item_{item_id}"


def prune_recent_seen() -> None:
    now = time.time()
    expired = [item_id for item_id, ts in SEEN_RECENT.items() if now - ts > RECENT_TTL_SECONDS]
    for item_id in expired:
        SEEN_RECENT.pop(item_id, None)


def should_skip_item_fast(item_id: int) -> bool:
    if item_id in BOUGHT_ITEM_IDS:
        return True
    if item_id in INFLIGHT_BUY_IDS:
        return True

    last_seen = SEEN_RECENT.get(item_id)
    if last_seen is not None and (time.time() - last_seen) < RECENT_TTL_SECONDS:
        return True

    return False


def register_seen_item(item_id: int) -> None:
    SEEN_RECENT[item_id] = time.time()


def get_rule_current_buy_count(rule_id: str) -> int:
    return RULE_BUY_COUNTS.get(rule_id, 0)

def get_rule_inflight_count(rule_id: str) -> int:
    return RULE_INFLIGHT_COUNTS.get(rule_id, 0)

def increment_rule_inflight_count(rule_id: str) -> None:
    RULE_INFLIGHT_COUNTS[rule_id] = RULE_INFLIGHT_COUNTS.get(rule_id, 0) + 1

def decrement_rule_inflight_count(rule_id: str) -> None:
    current = RULE_INFLIGHT_COUNTS.get(rule_id, 0)
    if current <= 1:
        RULE_INFLIGHT_COUNTS.pop(rule_id, None)
    else:
        RULE_INFLIGHT_COUNTS[rule_id] = current - 1

def is_rule_buy_limit_reached(selected_rule: dict) -> bool:
    buy_limit = selected_rule.get("buy_limit")
    if buy_limit is None:
        return False

    try:
        buy_limit = int(buy_limit)
    except Exception:
        return False

    if buy_limit <= 0:
        return True

    rule_id = selected_rule["rule_id"]
    success_count = get_rule_current_buy_count(rule_id)
    inflight_count = get_rule_inflight_count(rule_id)

    return (success_count + inflight_count) >= buy_limit


def increment_rule_buy_count(rule_id: str) -> None:
    RULE_BUY_COUNTS[rule_id] = RULE_BUY_COUNTS.get(rule_id, 0) + 1
    mark_state_dirty()


async def enqueue_log(file_path: str, channel: str, data: dict) -> None:
    await LOG_QUEUE.put({
        "file_path": file_path,
        "record": {
            "ts": time.time(),
            "dt_utc": now_utc_str(),
            "dt_local": now_local_str(),
            "channel": channel,
            "data": data,
        },
    })


async def logger_worker() -> None:
    while True:
        item = await LOG_QUEUE.get()
        try:
            file_path = item["file_path"]
            record = item["record"]
            line = json.dumps(record, ensure_ascii=False)
            with open(file_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception as e:
            print(f"[LOGGER] error: {type(e).__name__}: {e}")
        finally:
            LOG_QUEUE.task_done()


async def state_saver_worker() -> None:
    global STATE_DIRTY
    while True:
        await asyncio.sleep(STATE_SAVE_INTERVAL_SECONDS)
        prune_recent_seen()

        if STATE_DIRTY:
            try:
                save_state()
                STATE_DIRTY = False
            except Exception as e:
                print(f"[STATE] save error: {type(e).__name__}: {e}")


async def maybe_shutdown_client(client) -> None:
    if client is None:
        return

    for method_name in ("disconnect", "close"):
        method = getattr(client, method_name, None)
        if method is None:
            continue

        try:
            result = method()
            if inspect.isawaitable(result):
                await result
            return
        except Exception as e:
            print(f"[WS] client shutdown via {method_name} failed: {type(e).__name__}: {e}")


async def get_ws_token(session: aiohttp.ClientSession) -> str:
    headers = {
        "Authorization": f"Bearer {LIS_API_KEY}",
        "Accept": "application/json",
    }
    timeout = aiohttp.ClientTimeout(total=None, connect=20, sock_connect=20, sock_read=20)

    last_err = None
    for attempt in range(1, 6):
        try:
            print(f"[HTTP] ws-token attempt {attempt}/5 ...")
            async with session.get(WS_TOKEN_URL, headers=headers, timeout=timeout) as resp:
                text = await resp.text()
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status} body={text}")
                data = json.loads(text)
                return data["data"]["token"]
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            last_err = e
            print(f"[HTTP] ws-token attempt {attempt} failed: {type(e).__name__}: {e}")
            await asyncio.sleep(2 * attempt)

    raise RuntimeError(f"WS token request failed after retries. Last error: {last_err}")

def make_trace_ctx() -> dict:
    return {
        "trace_request_start_ts": None,
        "trace_connection_queued_start_ts": None,
        "trace_connection_queued_end_ts": None,
        "trace_connection_create_start_ts": None,
        "trace_connection_create_end_ts": None,
        "trace_request_headers_sent_ts": None,
        "trace_response_chunk_received_ts": None,
        "trace_request_end_ts": None,
        "trace_request_exception": None,
    }

def get_trace_dict(trace_config_ctx):
    trace_request_ctx = getattr(trace_config_ctx, "trace_request_ctx", None)
    if not trace_request_ctx:
        return None

    trace = trace_request_ctx.get("trace")
    if not isinstance(trace, dict):
        return None

    return trace

def build_trace_config() -> aiohttp.TraceConfig:
    trace_config = aiohttp.TraceConfig()

    async def on_request_start(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_request_start_ts"] = time.time()

    async def on_connection_queued_start(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_connection_queued_start_ts"] = time.time()

    async def on_connection_queued_end(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_connection_queued_end_ts"] = time.time()

    async def on_connection_create_start(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_connection_create_start_ts"] = time.time()

    async def on_connection_create_end(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_connection_create_end_ts"] = time.time()

    async def on_request_headers_sent(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_request_headers_sent_ts"] = time.time()

    async def on_response_chunk_received(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        if trace["trace_response_chunk_received_ts"] is None:
            trace["trace_response_chunk_received_ts"] = time.time()

    async def on_request_end(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_request_end_ts"] = time.time()

    async def on_request_exception(session, trace_config_ctx, params):
        trace = get_trace_dict(trace_config_ctx)
        if trace is None:
            return
        trace["trace_request_exception"] = str(params.exception)
        trace["trace_request_end_ts"] = time.time()

    trace_config.on_request_start.append(on_request_start)
    trace_config.on_connection_queued_start.append(on_connection_queued_start)
    trace_config.on_connection_queued_end.append(on_connection_queued_end)
    trace_config.on_connection_create_start.append(on_connection_create_start)
    trace_config.on_connection_create_end.append(on_connection_create_end)
    trace_config.on_request_headers_sent.append(on_request_headers_sent)
    trace_config.on_response_chunk_received.append(on_response_chunk_received)
    trace_config.on_request_end.append(on_request_end)
    trace_config.on_request_exception.append(on_request_exception)

    return trace_config

def build_trace_metrics(trace: dict) -> dict:
    def diff_ms(start_key: str, end_key: str):
        start = trace.get(start_key)
        end = trace.get(end_key)
        if start is None or end is None:
            return None
        return round((end - start) * 1000, 2)

    return {
        "trace_request_start_ts": trace.get("trace_request_start_ts"),
        "trace_connection_queued_start_ts": trace.get("trace_connection_queued_start_ts"),
        "trace_connection_queued_end_ts": trace.get("trace_connection_queued_end_ts"),
        "trace_connection_create_start_ts": trace.get("trace_connection_create_start_ts"),
        "trace_connection_create_end_ts": trace.get("trace_connection_create_end_ts"),
        "trace_request_headers_sent_ts": trace.get("trace_request_headers_sent_ts"),
        "trace_response_chunk_received_ts": trace.get("trace_response_chunk_received_ts"),
        "trace_request_end_ts": trace.get("trace_request_end_ts"),
        "trace_request_exception": trace.get("trace_request_exception"),

        "trace_queue_ms": diff_ms("trace_connection_queued_start_ts", "trace_connection_queued_end_ts"),
        "trace_connect_ms": diff_ms("trace_connection_create_start_ts", "trace_connection_create_end_ts"),
        "trace_send_to_first_byte_ms": diff_ms("trace_request_headers_sent_ts", "trace_response_chunk_received_ts"),
        "trace_total_http_ms": diff_ms("trace_request_start_ts", "trace_request_end_ts"),
    }

async def buy_item(
        http: aiohttp.ClientSession,
        *,
        item_id: int,
        max_price: float,
        selected_rule_id: str,
        session_id: int,
) -> dict:
    custom_id = make_custom_id(item_id)

    if not STEAM_PARTNER or not STEAM_TOKEN:
        return {
            "ok": False,
            "error": "STEAM_PARTNER or STEAM_TOKEN missing in .env",
            "request": {
                "session_id": session_id,
                "selected_rule_id": selected_rule_id,
                "item_id": item_id,
                "custom_id": custom_id,
                "max_price": max_price,
            },
        }

    payload = {
        "ids": [item_id],
        "partner": STEAM_PARTNER,
        "token": STEAM_TOKEN,
        "max_price": max_price,
        "custom_id": custom_id,
        "skip_unavailable": True,
    }

    headers = {
        "Authorization": f"Bearer {LIS_API_KEY}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    request_log = {
        "session_id": session_id,
        "selected_rule_id": selected_rule_id,
        "item_id": item_id,
        "custom_id": custom_id,
        "max_price": max_price,
        "payload": payload,
    }

    try:
        trace_ctx = make_trace_ctx()
        async with http.post(
                BUY_URL,
                headers=headers,
                json=payload,
                timeout=20,
                trace_request_ctx={"trace": trace_ctx},
        ) as resp:
            text = await resp.text()

            try:
                response_data = json.loads(text)
            except Exception:
                response_data = {"raw_text": text}

            return {
                "ok": 200 <= resp.status < 300,
                "http_status": resp.status,
                "request": request_log,
                "response": response_data,
                "trace": build_trace_metrics(trace_ctx),
            }
    except Exception as e:
        return {
            "ok": False,
            "error": f"{type(e).__name__}: {e}",
            "request": request_log,
            "trace": build_trace_metrics(trace_ctx),
        }


class ConnHandler(ClientEventHandler):
    def __init__(self, session_id: int):
        self.session_id = session_id
        self.disconnected_event = asyncio.Event()
        self.disconnect_code = None
        self.disconnect_reason = None

    async def on_connecting(self, ctx: ConnectingContext):
        print(f"[WS][session {self.session_id}] connecting: code={ctx.code} reason={ctx.reason}")

    async def on_connected(self, ctx: ConnectedContext):
        if not is_session_active(self.session_id):
            print(f"[WS][session {self.session_id}] connected but stale -> ignored")
            return
        print(f"[WS][session {self.session_id}] connected")

    async def on_disconnected(self, ctx: DisconnectedContext):
        self.disconnect_code = ctx.code
        self.disconnect_reason = ctx.reason
        print(f"[WS][session {self.session_id}] disconnected: code={ctx.code} reason={ctx.reason}")
        self.disconnected_event.set()


class MarketSubHandler(SubscriptionEventHandler):
    def __init__(self, session_id: int):
        self.session_id = session_id

    async def on_publication(self, ctx: PublicationContext):
        if not is_session_active(self.session_id):
            return

        raw = ctx.pub.data
        try:
            if isinstance(raw, (bytes, bytearray)):
                raw = raw.decode("utf-8", errors="replace")
            obj = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            return

        matched, matched_rules, e = match_any_rule(obj)
        if not matched:
            return

        item_id = e.get("id")
        if item_id is None:
            return

        try:
            item_id = int(item_id)
        except Exception:
            return

        if should_skip_item_fast(item_id):
            return

        selected_rule = matched_rules[0]
        buy_enabled = bool(selected_rule.get("buy_enabled", False))
        buy_limit = selected_rule.get("buy_limit")
        buy_limit_reached = is_rule_buy_limit_reached(selected_rule)
        action_mode = "buy" if buy_enabled and not buy_limit_reached else ("limit_reached" if buy_limit_reached else "test")

        register_seen_item(item_id)

        matched_ts = time.time()

        await enqueue_log(
            LOG_FILE,
            MARKET_CHANNEL,
            {
                "session_id": self.session_id,
                "selected_rule_id": selected_rule["rule_id"],
                "selected_rule_priority": selected_rule.get("priority"),
                "selected_rule_buy_enabled": buy_enabled,
                "selected_rule_buy_limit": buy_limit,
                "selected_rule_buy_limit_reached": buy_limit_reached,
                "selected_rule_current_buy_count": get_rule_current_buy_count(selected_rule["rule_id"]),
                "selected_rule_current_inflight_count": get_rule_inflight_count(selected_rule["rule_id"]),
                "action_mode": action_mode,
                "matched_rules": matched_rules,
                "event": obj,
            }
        )

        print(
            f"[MATCH][s{self.session_id}] "
            f"rule={selected_rule['rule_id']} "
            f"mode={action_mode} "
            f"id={item_id} "
            f"price={e['price']} "
            f"name={e['name']}"
        )

        if not buy_enabled or buy_limit_reached:
            return

        # Резервируем слот по правилу ДО постановки в очередь
        increment_rule_inflight_count(selected_rule["rule_id"])
        INFLIGHT_BUY_IDS.add(item_id)

        priority = int(selected_rule.get("priority", 1000))

        await BUY_QUEUE.put((
            priority,
            matched_ts,
            {
                "session_id": self.session_id,
                "item_id": item_id,
                "selected_rule": selected_rule,
                "event": e,
                "raw_event": obj,
                "matched_ts": matched_ts,
            }
        ))


class PurchaseSubHandler(SubscriptionEventHandler):
    def __init__(self, session_id: int):
        self.session_id = session_id

    async def on_publication(self, ctx: PublicationContext):
        if not is_session_active(self.session_id):
            return

        raw = ctx.pub.data
        try:
            if isinstance(raw, (bytes, bytearray)):
                raw = raw.decode("utf-8", errors="replace")
            obj = json.loads(raw) if isinstance(raw, str) else raw
        except Exception:
            obj = {"_raw": str(raw)}

        await enqueue_log(
            PURCHASE_LOG_FILE,
            PURCHASE_CHANNEL,
            {
                "session_id": self.session_id,
                "event": obj,
            }
        )


async def buy_worker(worker_id: int, http: aiohttp.ClientSession) -> None:
    while True:
        _, _, task = await BUY_QUEUE.get()

        item_id = task["item_id"]
        session_id = task["session_id"]
        selected_rule = task["selected_rule"]
        event = task["event"]
        matched_ts = float(task.get("matched_ts", time.time()))

        try:
            if item_id in BOUGHT_ITEM_IDS:
                await enqueue_log(
                    BUY_ATTEMPTS_LOG_FILE,
                    MARKET_CHANNEL,
                    {
                        "worker_id": worker_id,
                        "session_id": session_id,
                        "item_id": item_id,
                        "selected_rule_id": selected_rule["rule_id"],
                        "status": "skipped_already_bought",
                    }
                )
                continue


            price = event.get("price")
            if price is None:
                await enqueue_log(
                    BUY_ATTEMPTS_LOG_FILE,
                    MARKET_CHANNEL,
                    {
                        "worker_id": worker_id,
                        "session_id": session_id,
                        "item_id": item_id,
                        "selected_rule_id": selected_rule["rule_id"],
                        "status": "skipped_no_price",
                    }
                )
                continue

            buy_start_ts = time.time()

            buy_result = await buy_item(
                http,
                item_id=item_id,
                max_price=float(price),
                selected_rule_id=selected_rule["rule_id"],
                session_id=session_id,
            )

            buy_end_ts = time.time()

            queue_wait_ms = round((buy_start_ts - matched_ts) * 1000, 2)
            buy_request_ms = round((buy_end_ts - buy_start_ts) * 1000, 2)
            latency_ms = round((buy_end_ts - matched_ts) * 1000, 2)

            buy_result["worker_id"] = worker_id
            buy_result["matched_ts"] = matched_ts
            buy_result["buy_start_ts"] = buy_start_ts
            buy_result["buy_end_ts"] = buy_end_ts
            buy_result["queue_wait_ms"] = queue_wait_ms
            buy_result["buy_request_ms"] = buy_request_ms
            buy_result["latency_ms"] = latency_ms

            await enqueue_log(BUY_ATTEMPTS_LOG_FILE, MARKET_CHANNEL, buy_result)

            if buy_result.get("ok"):
                # Сначала снимаем inflight-слот по правилу,
                # потом увеличиваем success count.
                decrement_rule_inflight_count(selected_rule["rule_id"])

                BOUGHT_ITEM_IDS.add(item_id)
                increment_rule_buy_count(selected_rule["rule_id"])
                mark_state_dirty()

                print(f"[BUY][worker {worker_id}] success item_id={item_id} rule={selected_rule['rule_id']}")
            else:
                # При неуспешной покупке просто освобождаем inflight-слот
                decrement_rule_inflight_count(selected_rule["rule_id"])
                print(f"[BUY][worker {worker_id}] failed item_id={item_id}")

        except Exception as e:
            await enqueue_log(
                BUY_ATTEMPTS_LOG_FILE,
                MARKET_CHANNEL,
                {
                    "worker_id": worker_id,
                    "session_id": session_id,
                    "item_id": item_id,
                    "selected_rule_id": selected_rule["rule_id"],
                    "status": "exception",
                    "error": f"{type(e).__name__}: {e}",
                }
            )
        finally:
            INFLIGHT_BUY_IDS.discard(item_id)
            BUY_QUEUE.task_done()


async def run_single_connection(http: aiohttp.ClientSession, session_id: int) -> tuple[int | None, str | None]:
    client = None
    conn_handler = None

    try:
        token = await get_ws_token(http)
        print(f"[HTTP][session {session_id}] ws token OK")

        conn_handler = ConnHandler(session_id=session_id)
        client = Client(
            address=WS_ADDR,
            token=token,
            events=conn_handler,
        )

        print(f"[WS][session {session_id}] connecting...")
        await client.connect()

        market_sub = client.new_subscription(
            MARKET_CHANNEL,
            MarketSubHandler(session_id=session_id),
        )
        await market_sub.subscribe()
        print(f"[WS][session {session_id}] subscribed: {MARKET_CHANNEL}")

        purchase_sub = client.new_subscription(
            PURCHASE_CHANNEL,
            PurchaseSubHandler(session_id=session_id),
        )
        await purchase_sub.subscribe()
        print(f"[WS][session {session_id}] subscribed: {PURCHASE_CHANNEL}")

        print(f"[READY][session {session_id}] live")

        await conn_handler.disconnected_event.wait()
        return conn_handler.disconnect_code, conn_handler.disconnect_reason

    finally:
        await maybe_shutdown_client(client)


async def main() -> None:
    global ACTIVE_SESSION_ID

    load_state()

    print(f"[LOG] matched market events -> {Path(LOG_FILE).resolve()}")
    print(f"[LOG] purchase events -> {Path(PURCHASE_LOG_FILE).resolve()}")
    print(f"[LOG] buy attempts -> {Path(BUY_ATTEMPTS_LOG_FILE).resolve()}")
    print(f"[LOG] processed ids -> {Path(PROCESSED_IDS_FILE).resolve()}")
    print(f"[LOG] bought ids -> {Path(BOUGHT_ITEM_IDS_FILE).resolve()}")
    print(f"[LOG] rule buy counts -> {Path(RULE_BUY_COUNTS_FILE).resolve()}")
    print(f"[STATE] processed={len(PROCESSED_IDS)} bought={len(BOUGHT_ITEM_IDS)} rules={len(RULE_BUY_COUNTS)}")

    timeout = aiohttp.ClientTimeout(total=30)

    trace_config = build_trace_config()

    async with aiohttp.ClientSession(
            timeout=timeout,
            trust_env=True,
            trace_configs=[trace_config],
    ) as http:
        logger_task = asyncio.create_task(logger_worker())
        state_saver_task = asyncio.create_task(state_saver_worker())
        buy_workers = [
            asyncio.create_task(buy_worker(i + 1, http))
            for i in range(BUY_WORKER_COUNT)
        ]

        try:
            next_session_id = 1

            while True:
                session_id = next_session_id
                next_session_id += 1
                ACTIVE_SESSION_ID = session_id

                try:
                    print(f"\n[MAIN] starting websocket session {session_id}...")
                    code, reason = await run_single_connection(http, session_id)
                    print(f"[MAIN] session {session_id} ended: code={code} reason={reason}")
                    await asyncio.sleep(RECONNECT_DELAY_SECONDS)
                except asyncio.CancelledError:
                    raise
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    print(f"[MAIN] session {session_id} error: {type(e).__name__}: {e}")
                    await asyncio.sleep(RECONNECT_DELAY_SECONDS)

        finally:
            for task in buy_workers:
                task.cancel()
            logger_task.cancel()
            state_saver_task.cancel()

            await asyncio.gather(*buy_workers, return_exceptions=True)
            await asyncio.gather(logger_task, state_saver_task, return_exceptions=True)

            save_state()


if __name__ == "__main__":
    asyncio.run(main())