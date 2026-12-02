#!/usr/bin/env python3
"""Schedule FA values for one CALENDAR year from broker/bank data.

Computes, per foreign account and per holding:
  A3 (foreign equity & debt interest)   date of acquiring, initial value, peak value,
                                        closing value, gross amount credited (dividends/interest),
                                        gross proceeds from sale
  A2 (foreign custodial account)        peak balance, closing balance, gross amount credited
                                        split by nature (dividend / interest / sale proceeds / other)
All values in INR using the exchange-rate file you supply (normally SBI TT buying rate —
see references/foreign-assets.md for which date's rate each column uses).

Inputs
  --txns    CSV: account,date,type,symbol,quantity,price,amount,currency
            type is one of:
              OPEN      position held at the start of the year. date = ORIGINAL acquisition date,
                        price = cost per unit (for RSU: FMV at vest; ESPP: FMV/cost per your
                        basis note), quantity = units still held on 1 Jan
              OPEN_CASH cash balance in the account on 1 Jan (amount)
              BUY / VEST / ESPP   acquisition (quantity, price; amount optional = qty*price)
              SELL      disposal (quantity, amount = gross proceeds before fees)
              DIV       dividend, amount GROSS (before withholding)
              TAX_WH    foreign tax withheld (amount, positive number)
              INT       interest credited (amount)
              CASH_IN / CASH_OUT / FEE   cash movements (amount, positive number)
            A VEST/ESPP/BUY reduces cash only for BUY and ESPP (vests are not paid for);
            sell-to-cover = VEST of gross units + SELL of covered units.
  --prices  CSV: date,symbol,close    (daily closes; at least every trading day of the year
            for a reliable PEAK — without it peak uses transaction dates + 31-Dec only)
  --fx      CSV: date,currency,rate   (INR per 1 unit of foreign currency)
  --year    calendar year, e.g. 2025 (Schedule FA in the ITR for AY 2026-27)
  --peak-fx {daily,year_end}  daily = convert each day's value at that day's rate and take the max
            (default); year_end = convert the max foreign-currency value at the 31-Dec rate.
            Pick per references/foreign-assets.md and state the choice in the working papers.
  --income-fx {year_end,txn_date}  rate for dividends/interest/sale proceeds: year_end = 31-Dec
            SBI TTBR (Taxmann reading of the ITR instructions; default) or txn_date = rate on each
            credit date (also seen in practice). State the choice in the working papers.
  --per-lot emit one A3 row per acquisition lot instead of per symbol
  --fastds  FAST-DS 2026 valuation instead of Schedule FA: needs --quotes (CSV symbol,high,low for
            31-Mar-2026 or the preceding trading day) and --rbi-rate (RBI reference rate 31-Mar-2026,
            INR per unit). Uses the FULL transaction history (no OPEN rows needed). Each lot ever
            acquired up to 31-Mar-2026: held -> max(cost, avg(high,low)) x units; sold before
            31-Mar-2026 -> max(cost, sale price) x units sold (FIFO). See foreign-assets.md s.0.4.
  --json    machine-readable output

Missing exchange rate on a date -> the most recent earlier rate is used and counted in the
report (bank holidays). Missing price on a date -> last known close carried forward.

Usage: python3 schedule_fa.py --txns t.csv --prices p.csv --fx fx.csv --year 2025
       python3 schedule_fa.py --selftest
"""
import argparse
import bisect
import csv
import datetime as dt
import io
import json
import sys
from collections import defaultdict

ACQ = {"OPEN", "BUY", "VEST", "ESPP"}


def d(s):
    return dt.date.fromisoformat(s.strip()[:10])


def num(x):
    x = (x or "").replace(",", "").strip()
    return float(x) if x else 0.0


class Series:
    """date -> value with carry-forward of the last earlier value."""
    def __init__(self):
        self.dates, self.vals = [], []

    def add(self, date, v):
        self.dates.append(date); self.vals.append(v)

    def done(self):
        z = sorted(zip(self.dates, self.vals)); self.dates = [a for a, _ in z]; self.vals = [b for _, b in z]

    def at(self, date):
        i = bisect.bisect_right(self.dates, date) - 1
        if i < 0:
            return None, None
        return self.vals[i], self.dates[i]


def load(txns_f, prices_f, fx_f):
    txns = [r for r in csv.DictReader(txns_f)]
    for r in txns:
        r["date"] = d(r["date"]); r["type"] = r["type"].strip().upper()
        if r["type"] == "SELL_TO_COVER":  # same cash/holding effect as a sale (see foreign_cg.py for gains)
            r["type"] = "SELL"
        r["quantity"] = num(r.get("quantity")); r["price"] = num(r.get("price")); r["amount"] = num(r.get("amount"))
        r["currency"] = (r.get("currency") or "USD").strip().upper(); r["symbol"] = (r.get("symbol") or "").strip()
        r["account"] = r["account"].strip()
        if r["type"] in ACQ and not r["amount"]:
            r["amount"] = r["quantity"] * r["price"]
    txns.sort(key=lambda r: (r["date"], 0 if r["type"] in ("OPEN", "OPEN_CASH") else 1))
    prices = defaultdict(Series)
    if prices_f:
        for r in csv.DictReader(prices_f):
            prices[r["symbol"].strip()].add(d(r["date"]), num(r["close"]))
    for s in prices.values():
        s.done()
    fx = defaultdict(Series)
    for r in csv.DictReader(fx_f):
        fx[r["currency"].strip().upper()].add(d(r["date"]), num(r["rate"]))
    for s in fx.values():
        s.done()
    return txns, prices, fx


def compute(txns, prices, fx, year, peak_fx="daily", per_lot=False, income_fx="year_end"):
    start, end = dt.date(year, 1, 1), dt.date(year, 12, 31)
    report = {"year": year, "peak_fx": peak_fx, "income_fx": income_fx, "fx_fallbacks": 0, "price_fallbacks": 0,
              "warnings": [], "accounts": {}}
    fallback_days = set()

    def rate(cur, date):
        if cur == "INR":
            return 1.0
        v, on = fx[cur].at(date) if cur in fx else (None, None)
        if v is None:
            raise SystemExit(f"no exchange rate for {cur} on or before {date}")
        if on != date:
            report["fx_fallbacks"] += 1; fallback_days.add(str(date))
        return v

    def close(sym, date, last_trade_price):
        if sym in prices:
            v, on = prices[sym].at(date)
            if v is not None:
                if (date - on).days > 5:
                    report["price_fallbacks"] += 1
                return v
        return last_trade_price.get(sym)

    accounts = sorted({t["account"] for t in txns})
    for acct in accounts:
        tx = [t for t in txns if t["account"] == acct]
        cur = tx[0]["currency"]

        def inc_rate(date):
            return rate(cur, end if income_fx == "year_end" else date)
        lots = defaultdict(list)       # symbol -> [ {date, qty_orig, qty, cost_inr, cost_fc} ]
        held_any = defaultdict(list)   # symbol -> lots alive at some point in the year
        cash = 0.0
        credited = defaultdict(float)  # nature -> INR
        a3 = defaultdict(lambda: {"dividends_inr": 0.0, "interest_inr": 0.0, "proceeds_inr": 0.0,
                                  "withholding_inr": 0.0})
        last_trade = {}
        eval_dates = set()

        def apply(t, in_year):
            nonlocal cash
            ty, sym, amt = t["type"], t["symbol"], t["amount"]
            if ty in ACQ:
                lot = {"date": t["date"], "qty_orig": t["quantity"], "qty": t["quantity"],
                       "cost_fc": amt, "cost_inr": amt * rate(cur, t["date"])}
                lots[sym].append(lot)
                last_trade[sym] = t["price"] or (amt / t["quantity"] if t["quantity"] else 0)
                if ty in ("BUY", "ESPP"):
                    cash -= amt
            elif ty == "SELL":
                q = t["quantity"]
                for lot in lots[sym]:                      # FIFO
                    take = min(q, lot["qty"]); lot["qty"] -= take; q -= take
                    if q <= 1e-9:
                        break
                if q > 1e-6:
                    report["warnings"].append(f"{acct}: SELL of {t['quantity']} {sym} on {t['date']} exceeds holdings")
                cash += amt
                if t["quantity"]:
                    last_trade[sym] = amt / t["quantity"]
                if in_year:
                    inr = amt * inc_rate(t["date"]); a3[sym]["proceeds_inr"] += inr; credited["sale_proceeds"] += inr
            elif ty == "DIV":
                cash += amt
                if in_year:
                    inr = amt * inc_rate(t["date"]); a3[sym]["dividends_inr"] += inr; credited["dividend"] += inr
            elif ty == "TAX_WH":
                cash -= amt
                if in_year:
                    a3[sym]["withholding_inr"] += amt * inc_rate(t["date"])
            elif ty == "INT":
                cash += amt
                if in_year:
                    inr = amt * inc_rate(t["date"]); credited["interest"] += inr
                    if sym:
                        a3[sym]["interest_inr"] += inr
            elif ty in ("CASH_IN", "OPEN_CASH"):
                cash += amt
                if in_year and ty == "CASH_IN":
                    credited["other"] += amt * inc_rate(t["date"])
            elif ty in ("CASH_OUT", "FEE"):
                cash -= amt
            else:
                report["warnings"].append(f"{acct}: unknown type {ty} on {t['date']}")

        # replay history before the year (OPEN rows are dated at original acquisition; they define start lots)
        pre = [t for t in tx if t["date"] < start and t["type"] not in ("OPEN", "OPEN_CASH")]
        if pre:
            report["warnings"].append(f"{acct}: {len(pre)} transactions before {start} replayed to build opening "
                                      "lots — prefer OPEN rows from a 1-Jan holdings statement")
        for t in tx:
            if t["type"] in ("OPEN", "OPEN_CASH") or t["date"] < start:
                apply(t, False)
        for sym, ls in lots.items():
            held_any[sym] = [l for l in ls if l["qty"] > 1e-9]
        for sym in prices:
            eval_dates.update(x for x in prices[sym].dates if start <= x <= end)
        in_year = [t for t in tx if start <= t["date"] <= end and t["type"] not in ("OPEN", "OPEN_CASH")]
        eval_dates.update(t["date"] for t in in_year)
        eval_dates.add(end)

        peak = defaultdict(lambda: (0.0, None))
        peak_acct = (0.0, None)
        peak_fc = defaultdict(lambda: (0.0, None))
        peak_acct_fc = (0.0, None)
        ti = 0
        for day in sorted(eval_dates):
            while ti < len(in_year) and in_year[ti]["date"] <= day:
                t = in_year[ti]; apply(t, True)
                if t["type"] in ACQ:
                    held_any[t["symbol"]].append(lots[t["symbol"]][-1])
                ti += 1
            r = rate(cur, day)
            total_fc = cash
            for sym, ls in lots.items():
                q = sum(l["qty"] for l in ls)
                if q <= 1e-9:
                    continue
                px = close(sym, day, last_trade)
                if px is None:
                    continue
                v_fc = q * px; total_fc += v_fc
                if v_fc * r > peak[sym][0]:
                    peak[sym] = (v_fc * r, str(day))
                if v_fc > peak_fc[sym][0]:
                    peak_fc[sym] = (v_fc, str(day))
            if total_fc * r > peak_acct[0]:
                peak_acct = (total_fc * r, str(day))
            if total_fc > peak_acct_fc[0]:
                peak_acct_fc = (total_fc, str(day))

        r_end = rate(cur, end)
        rows = []
        for sym in sorted(held_any):
            ls = held_any[sym]
            if not ls:
                continue
            q_end = sum(l["qty"] for l in lots[sym])
            px_end = close(sym, end, last_trade) or 0.0
            pk, pk_day = peak[sym]
            if peak_fx == "year_end":
                pk, pk_day = peak_fc[sym][0] * r_end, peak_fc[sym][1]
            base = {"symbol": sym, "peak_value_inr": round(pk), "peak_on": pk_day,
                    "closing_units": round(q_end, 6), "closing_value_inr": round(q_end * px_end * r_end),
                    "gross_dividends_inr": round(a3[sym]["dividends_inr"]),
                    "gross_interest_inr": round(a3[sym]["interest_inr"]),
                    "gross_proceeds_inr": round(a3[sym]["proceeds_inr"]),
                    "foreign_tax_withheld_inr": round(a3[sym]["withholding_inr"])}
            if per_lot:
                for l in ls:
                    rows.append({**base, "date_acquired": str(l["date"]), "lot_units": l["qty_orig"],
                                 "initial_value_inr": round(l["cost_inr"]),
                                 "note": "peak/closing/credits are per symbol, not per lot"})
            else:
                rows.append({**base, "date_acquired": str(min(l["date"] for l in ls)),
                             "initial_value_inr": round(sum(l["cost_inr"] for l in ls)),
                             "lots": len(ls)})
        pa, pa_day = peak_acct
        if peak_fx == "year_end":
            pa, pa_day = peak_acct_fc[0] * r_end, peak_acct_fc[1]
        closing_bal = cash + sum(sum(l["qty"] for l in ls) * (close(s, end, last_trade) or 0) for s, ls in lots.items())
        report["accounts"][acct] = {
            "currency": cur, "rate_on_31_dec": r_end,
            "A2_custodial_account": {"peak_balance_inr": round(pa), "peak_on": pa_day,
                                     "closing_balance_inr": round(closing_bal * r_end),
                                     "closing_cash_fc": round(cash, 2),
                                     "gross_credited_inr": {k: round(v) for k, v in credited.items()}},
            "A3_holdings": rows}
        if not prices:
            report["warnings"].append("no price file: peak uses transaction dates and 31-Dec only (LOW CONFIDENCE)")
    report["fx_fallback_dates"] = sorted(fallback_days)[:50]
    return report


def fastds(txns, quotes, rbi_rate, valuation_date=dt.date(2026, 3, 31)):
    """FAST-DS 2026 Rule 3 valuation (Category 2 cap test is on the aggregate of this)."""
    lots, out, warnings = defaultdict(list), [], []
    for t in txns:
        if t["date"] > valuation_date:
            continue
        if t["type"] in ACQ:
            lots[(t["account"], t["symbol"])].append({"date": t["date"], "qty": t["quantity"], "left": t["quantity"],
                                                      "cost_pu": t["amount"] / t["quantity"] if t["quantity"] else 0,
                                                      "sold": []})
        elif t["type"] == "SELL":
            q, px = t["quantity"], (t["amount"] / t["quantity"] if t["quantity"] else 0)
            for lot in lots[(t["account"], t["symbol"])]:
                take = min(q, lot["left"])
                if take > 0:
                    lot["left"] -= take; lot["sold"].append((take, px, str(t["date"]))); q -= take
                if q <= 1e-9:
                    break
            if q > 1e-6:
                warnings.append(f"SELL {t['symbol']} {t['date']} exceeds known lots — history incomplete?")
    total = 0.0
    for (acct, sym), ls in sorted(lots.items()):
        hi, lo = quotes.get(sym, (None, None))
        avg = (hi + lo) / 2 if hi is not None else None
        if avg is None and any(l["left"] > 1e-9 for l in ls):
            warnings.append(f"no 31-Mar-2026 quote for {sym}: held units valued at cost only")
        for l in ls:
            held_fc = l["left"] * max(l["cost_pu"], avg if avg is not None else l["cost_pu"])
            sold_fc = sum(q * max(l["cost_pu"], px) for q, px, _ in l["sold"])
            v_inr = (held_fc + sold_fc) * rbi_rate
            total += v_inr
            out.append({"account": acct, "symbol": sym, "acquired": str(l["date"]), "units": l["qty"],
                        "cost_per_unit_fc": round(l["cost_pu"], 4), "units_held_31mar26": round(l["left"], 6),
                        "units_sold_before": round(l["qty"] - l["left"], 6), "value_fc": round(held_fc + sold_fc, 2),
                        "value_inr": round(v_inr)})
    return {"valuation_date": str(valuation_date), "rbi_reference_rate": rbi_rate, "lots": out,
            "aggregate_value_inr": round(total),
            "category2_cap_5cr_ok": total <= 5 * 10**7, "category1_cap_note": "Cat 1 cap (1 Cr) also adds untaxed income",
            "warnings": warnings,
            "caveats": ["RSU cost taken as vest-date FMV in the transaction file (UNVERIFIED for FAST-DS)",
                        "foreign bank accounts are valued at aggregate deposits since opening — not computed here",
                        "reinvested sale proceeds may reduce the old asset's value — not modelled"]}


def fmt_fastds(r):
    out = [f"FAST-DS 2026 VALUATION as on {r['valuation_date']} @ RBI ref rate {r['rbi_reference_rate']}",
           " account  symbol  acquired     units   held   sold   cost/u     value_fc      value_inr"]
    for l in r["lots"]:
        out.append(f" {l['account']:<8} {l['symbol']:<6} {l['acquired']}  {l['units']:>6} {l['units_held_31mar26']:>6} "
                   f"{l['units_sold_before']:>6} {l['cost_per_unit_fc']:>8} {l['value_fc']:>12,} {l['value_inr']:>14,}")
    out.append(f" AGGREGATE (Category 2 cap test, limit 5,00,00,000): {r['aggregate_value_inr']:,}  -> "
               f"{'within cap' if r['category2_cap_5cr_ok'] else 'OVER CAP — Category 2 barred'}")
    out += [f"WARNING: {w}" for w in r["warnings"]] + [f"CAVEAT: {c}" for c in r["caveats"]]
    return "\n".join(out)


def fmt(rep):
    out = [f"SCHEDULE FA WORKING — calendar year {rep['year']} (ITR for AY {rep['year']+1}-{str(rep['year']+2)[2:]})",
           f"peak conversion: {rep['peak_fx']}   income conversion: {rep['income_fx']}   fx fallbacks: {rep['fx_fallbacks']} (holiday dates used previous rate)"]
    for acct, a in rep["accounts"].items():
        a2 = a["A2_custodial_account"]
        out += [f"\n== Account {acct} ({a['currency']}, 31-Dec rate {a['rate_on_31_dec']}) ==",
                f" A2  peak balance {a2['peak_balance_inr']:>14,} (on {a2['peak_on']})   closing {a2['closing_balance_inr']:>14,}"
                f"   credited {a2['gross_credited_inr']}"]
        out.append(" A3  symbol   acquired     initial_value    peak_value(on)              closing   dividends  proceeds  wh_tax")
        for r in a["A3_holdings"]:
            out.append(f"     {r['symbol']:<7} {r['date_acquired']}  {r['initial_value_inr']:>12,}  {r['peak_value_inr']:>12,} ({r['peak_on']})"
                       f"  {r['closing_value_inr']:>12,}  {r['gross_dividends_inr']:>9,}  {r['gross_proceeds_inr']:>8,}  {r['foreign_tax_withheld_inr']:>6,}")
    for w in rep["warnings"]:
        out.append(f"WARNING: {w}")
    return "\n".join(out)


SELFTEST_TXNS = """account,date,type,symbol,quantity,price,amount,currency
BRK1,2022-03-15,OPEN,ACME,10,100,,USD
BRK1,2025-01-01,OPEN_CASH,,,,50,USD
BRK1,2025-03-01,VEST,ACME,5,120,,USD
BRK1,2025-06-02,DIV,ACME,,,30,USD
BRK1,2025-06-02,TAX_WH,ACME,,,7.5,USD
BRK1,2025-09-01,SELL,ACME,8,,1200,USD
"""
SELFTEST_PRICES = """date,symbol,close
2025-01-02,ACME,110
2025-03-01,ACME,120
2025-06-02,ACME,140
2025-07-15,ACME,160
2025-09-01,ACME,150
2025-12-31,ACME,130
"""
SELFTEST_FX = """date,currency,rate
2022-03-15,USD,75
2025-01-02,USD,85
2025-03-01,USD,86
2025-06-02,USD,85
2025-07-15,USD,86
2025-09-01,USD,87
2025-12-30,USD,88
"""


def selftest():
    rep = compute(*load(io.StringIO(SELFTEST_TXNS), io.StringIO(SELFTEST_PRICES), io.StringIO(SELFTEST_FX)), 2025)
    a = rep["accounts"]["BRK1"]; row = a["A3_holdings"][0]
    exp = {
        # initial: OPEN 10 @100 @75 = 75,000 ; VEST 5 @120 @86 = 51,600  -> 126,600
        "initial_value_inr": 126_600,
        # peak: 15 units * 160 * 86 = 206,400 on 2025-07-15
        "peak_value_inr": 206_400,
        # closing: 7 units * 130 * 88 (31-Dec uses 30-Dec rate, holiday fallback) = 80,080
        "closing_value_inr": 80_080,
        # income at 31-Dec rate (default --income-fx year_end; 30-Dec rate used as 31-Dec fallback = 88)
        "gross_dividends_inr": 2_640,       # 30 * 88
        "gross_proceeds_inr": 105_600,      # 1200 * 88
        "foreign_tax_withheld_inr": 660,    # 7.5 * 88
    }
    ok = True
    for k, v in exp.items():
        good = row[k] == v; ok &= good
        print(("ok  " if good else "FAIL"), k, row[k], "expected", v)
    # A2 closing: cash 50+30-7.5+1200 = 1272.5 ; holdings 7*130 = 910 -> 2182.5 * 88 = 192,060
    good = a["A2_custodial_account"]["closing_balance_inr"] == 192_060; ok &= good
    print(("ok  " if good else "FAIL"), "A2 closing", a["A2_custodial_account"]["closing_balance_inr"], "expected 192060")
    good = rep["fx_fallbacks"] >= 1; ok &= good
    print(("ok  " if good else "FAIL"), "fx fallback counted", rep["fx_fallbacks"])
    rep2 = compute(*load(io.StringIO(SELFTEST_TXNS), io.StringIO(SELFTEST_PRICES), io.StringIO(SELFTEST_FX)), 2025,
                   income_fx="txn_date")
    r2 = rep2["accounts"]["BRK1"]["A3_holdings"][0]
    good = (r2["gross_dividends_inr"], r2["gross_proceeds_inr"]) == (2_550, 104_400); ok &= good
    print(("ok  " if good else "FAIL"), "txn_date income fx", r2["gross_dividends_inr"], r2["gross_proceeds_inr"])
    # FAST-DS: lot1 10@100 (8 sold @150 -> 8*150; 2 held), lot2 5@120 held; quote hi 140 lo 120 -> avg 130
    txns, _, _ = load(io.StringIO(SELFTEST_TXNS), None, io.StringIO("date,currency,rate\n"))
    fd = fastds(txns, {"ACME": (140.0, 120.0)}, 85.0)
    exp_fc = 8 * 150 + 2 * 130 + 5 * 130          # 1200 + 260 + 650 = 2110
    good = fd["aggregate_value_inr"] == round(exp_fc * 85); ok &= good
    print(("ok  " if good else "FAIL"), "FAST-DS aggregate", fd["aggregate_value_inr"], "expected", round(exp_fc * 85))
    print("SELFTEST", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--txns"); ap.add_argument("--prices"); ap.add_argument("--fx")
    ap.add_argument("--year", type=int); ap.add_argument("--peak-fx", choices=["daily", "year_end"], default="daily")
    ap.add_argument("--per-lot", action="store_true"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--income-fx", choices=["year_end", "txn_date"], default="year_end")
    ap.add_argument("--fastds", action="store_true"); ap.add_argument("--quotes"); ap.add_argument("--rbi-rate", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.fastds:
        if not (a.txns and a.quotes and a.rbi_rate):
            ap.error("--fastds needs --txns, --quotes and --rbi-rate")
        txns, _, _ = load(open(a.txns), None, io.StringIO("date,currency,rate\n"))
        rep = fastds(txns, {r["symbol"].strip(): (num(r["high"]), num(r["low"])) for r in csv.DictReader(open(a.quotes))},
                     a.rbi_rate)
        print(json.dumps(rep, indent=2) if a.json else fmt_fastds(rep))
        return 0
    if not (a.txns and a.fx and a.year):
        ap.print_help(); return 2
    rep = compute(*load(open(a.txns), open(a.prices) if a.prices else None, open(a.fx)), a.year, a.peak_fx,
                  a.per_lot, a.income_fx)
    print(json.dumps(rep, indent=2) if a.json else fmt(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
