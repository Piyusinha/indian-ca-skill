#!/usr/bin/env python3
"""Capital gains on foreign shares (RSU / ESPP / bought shares) for one Indian financial year.

Rules applied (resident individual; references/foreign-assets.md, law-and-rates.md):
  - Shares listed abroad are not listed in India: held more than 24 months = long-term (s.112,
    12.5%), otherwise short-term at slab rates.
  - Cost of an RSU/ESPP lot = FMV on the vest/purchase date (the value taxed as a perquisite,
    s.49(2AA)), converted at the SBI TT buying rate on that date.
  - Sale value converted at the SBI TT buying rate on the LAST DAY OF THE MONTH BEFORE the sale
    (Rule 115). Where no rate is published that day, the most recent earlier rate is used.
  - Sell-to-cover: type SELL_TO_COVER (shares sold to pay tax on a release; brokers label them e.g.
    "SELL SHORT EXEMPT" / "SP Company Due" and often date them a day BEFORE the release) is matched
    to the nearest VEST/ESPP lot of that symbol within 7 days either side. A plain SELL on the vest
    day or up to 3 days after it also prefers that vest. Every other sale is first-in, first-out.
  - Losses are reported as negative gains; they are never set off against salary.

Input  --txns  CSV account,date,type,symbol,quantity,price,amount,currency  (same file as
               schedule_fa.py). Uses OPEN (acquisition date + cost/unit), VEST, ESPP, BUY, SELL
               (amount = gross proceeds). Include every acquisition since the first lot so FIFO is right.
       --fx    CSV date,currency,rate (INR per unit)
       --fy    e.g. 2025-26
Output one row per (sale, lot) pair inside the FY, plus totals. --json for machines.

Usage: python3 foreign_cg.py --txns t.csv --fx fx.csv --fy 2025-26 [--json]
       python3 foreign_cg.py --selftest
"""
import argparse
import bisect
import csv
import datetime as dt
import io
import json
import sys


def d(s):
    return dt.date.fromisoformat(s.strip())


class Rates:
    def __init__(self, rows):
        self.by_ccy = {}
        for r in rows:
            self.by_ccy.setdefault(r["currency"].strip().upper(), []).append((d(r["date"]), float(r["rate"])))
        for v in self.by_ccy.values():
            v.sort()

    def on_or_before(self, ccy, day):
        series = self.by_ccy.get(ccy.upper())
        if not series:
            raise SystemExit(f"no exchange rates for {ccy}")
        i = bisect.bisect_right([x[0] for x in series], day) - 1
        if i < 0:
            raise SystemExit(f"no {ccy} rate on or before {day}")
        return series[i]


def month_end_before(day):
    return day.replace(day=1) - dt.timedelta(days=1)


def is_long_term(acq, sale):
    # More than 24 months: the 24-month anniversary must have passed.
    try:
        anniv = acq.replace(year=acq.year + 2)
    except ValueError:  # 29 Feb
        anniv = acq.replace(year=acq.year + 2, day=28)
    return sale > anniv


def fy_bounds(fy):
    start = int(fy.split("-")[0])
    return dt.date(start, 4, 1), dt.date(start + 1, 3, 31)


def compute(txn_rows, fx_rows, fy):
    rates = Rates(fx_rows)
    fy_start, fy_end = fy_bounds(fy)
    acq_types = ("OPEN", "VEST", "ESPP", "BUY")
    vests = [(d(r["date"]), (r.get("symbol") or "").strip()) for r in txn_rows if r["type"].strip().upper() in ("VEST", "ESPP")]

    def match_vest(r):
        # nearest release of the same symbol within 7 days, for a sell-to-cover
        day, sym = d(r["date"]), (r.get("symbol") or "").strip()
        near = [v for v, s in vests if s == sym and abs((v - day).days) <= 7]
        return min(near, key=lambda v: abs((v - day).days)) if near else None

    def sort_key(r):
        t = r["type"].strip().upper()
        day = d(r["date"])
        if t == "SELL_TO_COVER":
            v = match_vest(r)
            if v:
                day = max(day, v)  # process right after the release it pays for
        return (day, 0 if t in acq_types else 1)

    rows = sorted(txn_rows, key=sort_key)
    lots = {}  # symbol -> list of dicts (FIFO order by acquisition date)
    out = []
    warnings = []
    for r in rows:
        t = r["type"].strip().upper()
        sym = (r.get("symbol") or "").strip()
        ccy = (r.get("currency") or "USD").strip()
        if t in ("OPEN", "VEST", "ESPP", "BUY"):
            q = float(r["quantity"])
            price = float(r["price"]) if r.get("price") else float(r["amount"]) / q
            lots.setdefault(sym, []).append({"acq": d(r["date"]), "left": q, "price": price, "ccy": ccy, "kind": t})
            lots[sym].sort(key=lambda x: x["acq"])
        elif t in ("SELL", "SELL_TO_COVER"):
            sale_day = d(r["date"])
            q_total = float(r["quantity"])
            proceeds = float(r["amount"])
            pool = [l for l in lots.get(sym, []) if l["left"] > 1e-9]
            if t == "SELL_TO_COVER":
                v = match_vest(r)
                same = [l for l in pool if l["kind"] in ("VEST", "ESPP") and l["acq"] == v]
            else:
                # A plain sale on the vest day or up to 3 days after prefers that vest.
                same = [l for l in pool if l["kind"] in ("VEST", "ESPP") and 0 <= (sale_day - l["acq"]).days <= 3]
            order = same + [l for l in pool if l not in same]
            need = q_total
            for lot in order:
                if need <= 1e-9:
                    break
                take = min(lot["left"], need)
                lot["left"] -= take
                need -= take
                if not (fy_start <= sale_day <= fy_end):
                    continue
                s_rate_day, s_rate = rates.on_or_before(ccy, month_end_before(sale_day))
                c_rate_day, c_rate = rates.on_or_before(lot["ccy"], lot["acq"])
                sale_usd = proceeds * take / q_total
                cost_usd = lot["price"] * take
                sale_inr = round(sale_usd * s_rate)
                cost_inr = round(cost_usd * c_rate)
                out.append({
                    "symbol": sym, "sale_date": sale_day.isoformat(), "acquired": lot["acq"].isoformat(),
                    "quantity": round(take, 6), "sale_fc": round(sale_usd, 2), "cost_fc": round(cost_usd, 2), "currency": ccy,
                    "sale_rate": s_rate, "sale_rate_date": s_rate_day.isoformat(),
                    "cost_rate": c_rate, "cost_rate_date": c_rate_day.isoformat(),
                    "sale_inr": sale_inr, "cost_inr": cost_inr, "gain_inr": sale_inr - cost_inr,
                    "term": "long" if is_long_term(lot["acq"], sale_day) else "short",
                })
            if need > 1e-6:
                warnings.append(f"{sale_day} sale of {q_total} {sym}: {round(need, 6)} units had no matching purchase/vest - add earlier statements")
    stcg = sum(x["gain_inr"] for x in out if x["term"] == "short")
    ltcg = sum(x["gain_inr"] for x in out if x["term"] == "long")
    return {
        "fy": fy, "rows": out, "warnings": warnings,
        "totals": {
            "sale_inr": sum(x["sale_inr"] for x in out), "cost_inr": sum(x["cost_inr"] for x in out),
            "stcg_inr": stcg, "ltcg_inr": ltcg,
        },
    }


def selftest():
    fx = [{"date": a, "currency": "USD", "rate": b} for a, b in [
        ("2023-01-02", 80.0), ("2025-01-31", 86.0), ("2025-02-21", 86.3), ("2025-04-30", 84.25),
        ("2025-05-21", 85.2), ("2025-05-30", 85.1)]]  # 31 May is a holiday -> 30 May used
    tx = [
        {"date": "2023-01-02", "type": "BUY", "symbol": "X", "quantity": "10", "price": "100", "amount": "", "currency": "USD"},
        {"date": "2025-02-21", "type": "VEST", "symbol": "X", "quantity": "66", "price": "199.94", "amount": "", "currency": "USD"},
        {"date": "2025-02-21", "type": "SELL", "symbol": "X", "quantity": "21", "price": "", "amount": "4273.21", "currency": "USD"},
        {"date": "2025-05-21", "type": "VEST", "symbol": "X", "quantity": "67", "price": "204.77", "amount": "", "currency": "USD"},
        {"date": "2025-05-21", "type": "SELL", "symbol": "X", "quantity": "21", "price": "", "amount": "4197.88", "currency": "USD"},
        {"date": "2025-06-06", "type": "SELL", "symbol": "X", "quantity": "20", "price": "", "amount": "4400.00", "currency": "USD"},
    ]
    r = compute(tx, fx, "2025-26")
    rows = r["rows"]
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("ok   " if cond else "FAIL ") + msg)
        ok = ok and cond

    # Feb sale is in FY 2024-25: not reported.
    check(all(x["sale_date"] >= "2025-04-01" for x in rows), "only sales inside the FY are reported")
    s2c = rows[0]
    check(s2c["acquired"] == "2025-05-21" and s2c["quantity"] == 21, "sell-to-cover matched to the same-day vest")
    check(s2c["sale_inr"] == round(4197.88 * 84.25) and s2c["cost_inr"] == round(21 * 204.77 * 85.2), "Rule 115 sale rate, vest-date cost rate")
    fifo = rows[1]
    check(fifo["acquired"] == "2023-01-02" and fifo["quantity"] == 10 and fifo["term"] == "long", "June sale takes the 2023 lot first (FIFO) and it is long-term")
    check(rows[2]["acquired"] == "2025-02-21" and rows[2]["quantity"] == 10 and rows[2]["sale_rate"] == 85.1, "rest from the Feb 2025 lot; holiday month-end uses the earlier rate")
    check(rows[1]["sale_inr"] + rows[2]["sale_inr"] in (round(4400 * 85.1) - 1, round(4400 * 85.1), round(4400 * 85.1) + 1), "proceeds split pro rata")
    # Sell-to-cover dated the day BEFORE the release still takes that release's lot.
    tx2 = [
        {"date": "2023-01-02", "type": "BUY", "symbol": "X", "quantity": "10", "price": "100", "amount": "", "currency": "USD"},
        {"date": "2025-05-20", "type": "SELL_TO_COVER", "symbol": "X", "quantity": "21", "price": "", "amount": "4197.88", "currency": "USD"},
        {"date": "2025-05-21", "type": "VEST", "symbol": "X", "quantity": "67", "price": "204.77", "amount": "", "currency": "USD"},
    ]
    r2 = compute(tx2, fx, "2025-26")["rows"]
    check(len(r2) == 1 and r2[0]["acquired"] == "2025-05-21" and r2[0]["sale_date"] == "2025-05-20", "sell-to-cover a day before the release is matched to it")
    tx.append({"date": "2025-07-01", "type": "SELL", "symbol": "X", "quantity": "999", "price": "", "amount": "1", "currency": "USD"})
    check(any("no matching" in w for w in compute(tx, fx, "2025-26")["warnings"]), "selling more than held is flagged")
    print("SELFTEST PASSED" if ok else "SELFTEST FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--txns")
    ap.add_argument("--fx")
    ap.add_argument("--fy")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not (a.txns and a.fx and a.fy):
        ap.error("--txns, --fx and --fy are required")
    read = lambda p: list(csv.DictReader(sys.stdin if p == "-" else open(p, newline="")))
    res = compute(read(a.txns), read(a.fx), a.fy)
    if a.json:
        print(json.dumps(res))
        return 0
    print(f"Foreign share sales, FY {a.fy}")
    print(f"{'sale':<11}{'acquired':<11}{'qty':>7}{'sale INR':>12}{'cost INR':>12}{'gain INR':>11}  term")
    for x in res["rows"]:
        print(f"{x['sale_date']:<11}{x['acquired']:<11}{x['quantity']:>7g}{x['sale_inr']:>12,}{x['cost_inr']:>12,}{x['gain_inr']:>11,}  {x['term']}")
    t = res["totals"]
    print(f"Total sale {t['sale_inr']:,}  cost {t['cost_inr']:,}  STCG {t['stcg_inr']:,}  LTCG {t['ltcg_inr']:,}")
    for w in res["warnings"]:
        print("WARNING:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
