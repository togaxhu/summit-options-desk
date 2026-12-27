"""Summit Options Desk - live options paper bot for predicted.gg.

MPPM gamma=10 over five NYSE sessions punishes variance, so this desk buys
only defined-risk long premium: one near-the-money contract per liquid
underlying (SPY, QQQ, AAPL, MSFT, NVDA, AMZN), expiry at least ten days past
the race end so theta decay over the week stays modest, call when the
20-day trend is up and put when it is down (Yahoo daily bars). Premium per
name is roughly 0.3-1% of the $100k paper equity; worst case is the premium
paid, never a liquidation. Positions are sold back before the deadline,
which also lifts fills past the ten-fill gate (6 opens + 6 closes), and at
least one US listed option fill puts the window on the NYSE grid.
Every race order is tagged mf1.<commit8>.<n>.

Env (never commit keys): CT_API_KEY, RACE_COMMIT8, SEQ_START.
"""
from __future__ import annotations
import datetime, json, os, subprocess, sys, urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://predicted.gg").rstrip("/")
UNDERLYINGS = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMZN"]
MIN_EXPIRY = "2027-01-15"

def api(method, path, payload=None):
    cmd = ["curl", "-sS", "-m", "60", "-X", method, API + path,
           "-H", "Accept: application/json",
           "-H", f"Authorization: Bearer {os.environ['CT_API_KEY']}"]
    data = None
    if payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        data = json.dumps(payload).encode()
    out = subprocess.run(cmd, input=data, capture_output=True, check=True)
    return json.loads(out.stdout.decode())

def daily_closes(symbol):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           "?range=3mo&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    doc = json.loads(urllib.request.urlopen(req, timeout=30).read())
    closes = doc["chart"]["result"][0]["indicators"]["quote"][0]["close"]
    return [float(c) for c in closes if c is not None]

def trend_up(closes):
    if len(closes) < 20:  # not enough bars for a 20-day mean: no signal
        return False
    ma5 = sum(closes[-5:]) / 5; ma20 = sum(closes[-20:]) / 20
    return closes[-1] > ma20 and ma5 > ma20

def pick_contract(underlying, spot, want_call):
    """Nearest-strike listed contract expiring on/after MIN_EXPIRY.

    Instruments paginate in symbol order, so jump the cursor straight to
    the first eligible expiry (OCC: ROOT + YYMMDD + C/P + strike*1000 in
    8 digits) instead of walking every expired chain.
    """
    import base64, urllib.parse
    yymmdd = MIN_EXPIRY[2:].replace("-", "")
    side = "C" if want_call else "P"
    anchor = f"{underlying}{yymmdd}{side}{int(spot * 0.8 * 1000):08d}"
    cursor = urllib.parse.quote(base64.b64encode(anchor.encode()).decode().rstrip("="))
    best = None
    for _ in range(6):
        doc = api("GET", f"/v1/instruments?asset_class=option"
                         f"&underlying={underlying}&cursor={cursor}")
        for it in doc.get("items", []):
            if (it.get("expiration") or "") < MIN_EXPIRY: continue
            if (it.get("option_type") == "call") != want_call: continue
            if (it.get("expiration") or "") > "2027-02-01": continue
            dist = abs(float(it["strike"]) - spot)
            if best is None or dist < best[0]: best = (dist, it)
        cursor = urllib.parse.quote(doc["next_cursor"]) if doc.get("next_cursor") else None
        if not doc.get("has_more") or not cursor: break
        if best and best[0] < spot * 0.01: break
    return best[1] if best else None

class Tagger:
    def __init__(self):
        self.commit8 = os.environ["RACE_COMMIT8"]
        self.seq = int(os.environ.get("SEQ_START", "1"))
    def next_id(self):
        tag = f"mf1.{self.commit8}.{self.seq}"; self.seq += 1; return tag

def place(tagger, symbol, side, qty):
    order = {"client_order_id": tagger.next_id(), "symbol": symbol,
             "asset_class": "option", "side": side, "type": "market",
             "time_in_force": "day", "qty": str(qty)}
    accepted = api("POST", "/v1/orders", order)
    o = accepted.get("order", {})
    print(order["client_order_id"], side, symbol, qty,
          o.get("status"), o.get("filled_qty"), o.get("avg_fill_price"))
    return accepted

def positions():
    doc = api("GET", "/v1/positions")
    return {p["symbol"]: p for p in doc.get("items", [])
            if float(p.get("qty") or 0) != 0}

def open_book():
    tagger = Tagger(); held = positions()
    held_underlyings = {s.rstrip("0123456789CP") for s in held}
    for u in UNDERLYINGS:
        if u in held_underlyings:
            print(u, "already held, skip"); continue
        try:
            closes = daily_closes(u)
        except Exception as exc:  # one name's data outage must not
            print(u, "data error, skip:", exc); continue  # block the book
        if len(closes) < 20:
            print(u, "only", len(closes), "closes, skip"); continue
        spot = closes[-1]; up = trend_up(closes)
        contract = pick_contract(u, spot, up)
        print(u, "spot", spot, "trend_up", up,
              "contract", contract["symbol"] if contract else None)
        if contract: place(tagger, contract["symbol"], "buy", 1)
    print("next SEQ_START", tagger.seq)

def close_all():
    tagger = Tagger()
    for symbol, pos in positions().items():
        qty = str(pos["qty"])
        place(tagger, symbol, "sell" if float(qty) > 0 else "buy",
              qty.lstrip("-"))
    print("next SEQ_START", tagger.seq)

def status():
    a = api("GET", "/v1/account")
    print("equity", a.get("equity"), "cash", a.get("cash"),
          "realized", a.get("realized_pnl"), "unrealized", a.get("unrealized_pnl"))
    for s, p in positions().items():
        print(s, p.get("qty"), p.get("avg_entry_price"),
              p.get("mark_price"), p.get("unrealized_pnl"))

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"open": open_book, "close": close_all, "status": status}[cmd]()
