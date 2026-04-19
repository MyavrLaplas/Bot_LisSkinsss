import asyncio
import inspect
import json
import os
import time
import threading
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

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
MOSCOW_TZ = ZoneInfo("Europe/Moscow")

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

_log_lock = threading.Lock()

ACTIVE_SESSION_ID = None


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def now_moscow_iso() -> str:
    return datetime.now(MOSCOW_TZ).strftime("%Y-%m-%d %H:%M:%S")


def log_event(file_path: str, channel: str, obj: dict) -> None:
    record = {
        #"ts": time.time(),
        #"dt_utc": now_utc_iso(),
        "dt_local": now_moscow_iso(),
        "channel": channel,
        "data": obj,
    }
    line = json.dumps(record, ensure_ascii=False)

    with _log_lock:
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def load_int_id_set(file_path: str) -> set[int]:
    if not os.path.exists(file_path):
        return set()

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, list):
            result = set()
            for x in data:
                try:
                    result.add(int(x))
                except Exception:
                    pass
            return result

        return set()
    except Exception:
        return set()


def save_int_id_set(file_path: str, ids_set: set[int]) -> None:
    with _log_lock:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(sorted(ids_set), f, ensure_ascii=False, indent=2)


def load_rule_buy_counts() -> dict[str, int]:
    if not os.path.exists(RULE_BUY_COUNTS_FILE):
        return {}

    try:
        with open(RULE_BUY_COUNTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            result = {}
            for key, value in data.items():
                try:
                    result[str(key)] = int(value)
                except Exception:
                    pass
            return result

        return {}
    except Exception:
        return {}


def save_rule_buy_counts(rule_buy_counts: dict[str, int]) -> None:
    with _log_lock:
        with open(RULE_BUY_COUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(rule_buy_counts, f, ensure_ascii=False, indent=2)


PROCESSED_IDS = load_int_id_set(PROCESSED_IDS_FILE)
BOUGHT_ITEM_IDS = load_int_id_set(BOUGHT_ITEM_IDS_FILE)

RULE_BUY_COUNTS = load_rule_buy_counts()

def is_session_active(session_id: int) -> bool:
    return session_id == ACTIVE_SESSION_ID


def make_custom_id(item_id: int) -> str:
    """
    Детерминированный custom_id.
    Важный момент: он должен быть стабильным для одного item_id,
    чтобы защищать от дублей.
    """
    return f"lis_item_{item_id}"


def is_rule_buy_limit_reached(selected_rule: dict) -> bool:
    rule_id = selected_rule["rule_id"]
    buy_limit = selected_rule.get("buy_limit")

    # Если лимит не задан -> ограничений нет
    if buy_limit is None:
        return False

    try:
        buy_limit = int(buy_limit)
    except Exception:
        return False

    # 0 или меньше -> не покупать вообще
    if buy_limit <= 0:
        return True

    current_count = RULE_BUY_COUNTS.get(rule_id, 0)
    return current_count >= buy_limit


def increment_rule_buy_count(rule_id: str) -> None:
    current_count = RULE_BUY_COUNTS.get(rule_id, 0)
    RULE_BUY_COUNTS[rule_id] = current_count + 1
    save_rule_buy_counts(RULE_BUY_COUNTS)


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


async def buy_item(
        http: aiohttp.ClientSession,
        *,
        item_id: int,
        max_price: float,
        selected_rule_id: str,
        session_id: int,
) -> dict:
    if not STEAM_PARTNER or not STEAM_TOKEN:
        return {
            "ok": False,
            "error": "STEAM_PARTNER or STEAM_TOKEN missing in .env",
            "custom_id": make_custom_id(item_id),
        }

    custom_id = make_custom_id(item_id)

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
        async with http.post(BUY_URL, headers=headers, json=payload, timeout=20) as resp:
            text = await resp.text()

            try:
                response_data = json.loads(text)
            except Exception:
                response_data = {"raw_text": text}

            result = {
                "ok": 200 <= resp.status < 300,
                "http_status": resp.status,
                "request": request_log,
                "response": response_data,
            }

            return result

    except Exception as e:
        return {
            "ok": False,
            "error": f"{type(e).__name__}: {e}",
            "request": request_log,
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
            print(f"[WS][session {self.session_id}] connected but session is stale -> ignored")
            return

        print(f"[WS][session {self.session_id}] connected")

    async def on_disconnected(self, ctx: DisconnectedContext):
        self.disconnect_code = ctx.code
        self.disconnect_reason = ctx.reason

        print(f"[WS][session {self.session_id}] disconnected: code={ctx.code} reason={ctx.reason}")
        self.disconnected_event.set()


class MarketSubHandler(SubscriptionEventHandler):
    def __init__(self, session_id: int, http: aiohttp.ClientSession):
        self.session_id = session_id
        self.http = http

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

        # 1) dedup всех уже обработанных matched-событий
        if item_id in PROCESSED_IDS:
            return

        selected_rule = matched_rules[0]
        buy_enabled = bool(selected_rule.get("buy_enabled", False))
        action_mode = "buy" if buy_enabled else "test"

        buy_limit = selected_rule.get("buy_limit")
        buy_limit_reached = is_rule_buy_limit_reached(selected_rule)

        if buy_enabled and buy_limit_reached:
            action_mode = "limit_reached"

        log_event(
            LOG_FILE,
            MARKET_CHANNEL,
            {
                "session_id": self.session_id,
                "selected_rule_id": selected_rule["rule_id"],
                "selected_rule_priority": selected_rule.get("priority"),
                "selected_rule_buy_enabled": buy_enabled,
                "selected_rule_buy_limit": buy_limit,
                "selected_rule_buy_limit_reached": buy_limit_reached,
                "selected_rule_current_buy_count": RULE_BUY_COUNTS.get(selected_rule["rule_id"], 0),
                "action_mode": action_mode,
                "matched_rules": matched_rules,
                "event": obj,
            }
        )

        PROCESSED_IDS.add(item_id)
        save_int_id_set(PROCESSED_IDS_FILE, PROCESSED_IDS)

        print("\n[MATCHED MARKET EVENT]")
        print(f"  session_id: {self.session_id}")
        print(f"  selected_rule_id: {selected_rule['rule_id']}")
        print(f"  selected_rule_priority: {selected_rule.get('priority')}")
        print(f"  selected_rule_buy_enabled: {buy_enabled}")
        print(f"  action_mode: {action_mode}")
        print(f"  selected_rule_buy_limit: {buy_limit}")
        print(f"  selected_rule_current_buy_count: {RULE_BUY_COUNTS.get(selected_rule['rule_id'], 0)}")
        print(f"  selected_rule_buy_limit_reached: {buy_limit_reached}")
        print(f"  matched_rules: {[x['rule_id'] for x in matched_rules]}")
        print(f"  event: {e['event']}")
        print(f"  id: {e['id']}")
        print(f"  name: {e['name']}")
        print(f"  price: {e['price']}")
        print(f"  item_float: {e['item_float']}")
        print(f"  item_paint_seed: {e['item_paint_seed']}")
        print(f"  stickers: {e['sticker_names']}")

        # 2) если правило не боевое - только анализируем рынок
        if not buy_enabled:
            return

        if buy_limit_reached:
            print(f"[BUY] rule={selected_rule['rule_id']} buy_limit reached -> skip")
            return

        # 3) защита от повторной покупки того же item_id
        if item_id in BOUGHT_ITEM_IDS:
            print(f"[BUY] item_id={item_id} already in bought set -> skip")
            return

        if e["price"] is None:
            print(f"[BUY] item_id={item_id} has no price -> skip")
            return

        print(f"[BUY] attempting to buy item_id={item_id} by rule={selected_rule['rule_id']} ...")

        buy_result = await buy_item(
            self.http,
            item_id=item_id,
            max_price=float(e["price"]),
            selected_rule_id=selected_rule["rule_id"],
            session_id=self.session_id,
        )

        log_event(BUY_ATTEMPTS_LOG_FILE, MARKET_CHANNEL, buy_result)

        if buy_result.get("ok"):
            BOUGHT_ITEM_IDS.add(item_id)
            save_int_id_set(BOUGHT_ITEM_IDS_FILE, BOUGHT_ITEM_IDS)

            increment_rule_buy_count(selected_rule["rule_id"])

            print(f"[BUY] success item_id={item_id}")
            print(f"[BUY] rule={selected_rule['rule_id']} new_count={RULE_BUY_COUNTS.get(selected_rule['rule_id'], 0)}")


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

        log_event(
            PURCHASE_LOG_FILE,
            PURCHASE_CHANNEL,
            {
                "session_id": self.session_id,
                "event": obj,
            }
        )

        print(f"\n[PURCHASE EVENT][session {self.session_id}]")
        print(json.dumps(obj, ensure_ascii=False, indent=2))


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
            MarketSubHandler(session_id=session_id, http=http),
        )
        await market_sub.subscribe()
        print(f"[WS][session {session_id}] subscribed: {MARKET_CHANNEL}")

        purchase_sub = client.new_subscription(
            PURCHASE_CHANNEL,
            PurchaseSubHandler(session_id=session_id),
        )
        await purchase_sub.subscribe()
        print(f"[WS][session {session_id}] subscribed: {PURCHASE_CHANNEL}")

        print(f"\n[READY][session {session_id}] Waiting for events... (Ctrl+C to stop)")

        await conn_handler.disconnected_event.wait()

        return conn_handler.disconnect_code, conn_handler.disconnect_reason

    finally:
        await maybe_shutdown_client(client)


async def main():
    global ACTIVE_SESSION_ID

    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(timeout=timeout, trust_env=True) as http:
        print(f"[LOG] matched market events -> {os.path.abspath(LOG_FILE)}")
        print(f"[LOG] purchase events -> {os.path.abspath(PURCHASE_LOG_FILE)}")
        print(f"[LOG] buy attempts -> {os.path.abspath(BUY_ATTEMPTS_LOG_FILE)}")
        print(f"[LOG] processed ids -> {os.path.abspath(PROCESSED_IDS_FILE)}")
        print(f"[LOG] bought ids -> {os.path.abspath(BOUGHT_ITEM_IDS_FILE)}")
        print(f"[LOG] rule buy counts -> {os.path.abspath(RULE_BUY_COUNTS_FILE)}")
        print(f"[STATE] loaded processed ids: {len(PROCESSED_IDS)}")
        print(f"[STATE] loaded bought ids: {len(BOUGHT_ITEM_IDS)}")
        print(f"[STATE] loaded rule buy counts: {len(RULE_BUY_COUNTS)}")

        reconnect_delay = 3
        next_session_id = 1

        while True:
            session_id = next_session_id
            next_session_id += 1

            ACTIVE_SESSION_ID = session_id

            try:
                print(f"\n[MAIN] starting new websocket session {session_id}...")
                code, reason = await run_single_connection(http, session_id)
                print(f"[MAIN] session {session_id} ended: code={code} reason={reason}")
                await asyncio.sleep(reconnect_delay)

            except asyncio.CancelledError:
                raise
            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"[MAIN] session {session_id} loop error: {type(e).__name__}: {e}")
                await asyncio.sleep(reconnect_delay)


if __name__ == "__main__":
    asyncio.run(main())