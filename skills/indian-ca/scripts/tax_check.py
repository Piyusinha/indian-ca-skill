#!/usr/bin/env python3
"""Independent "Path B" tax check for resident individuals, FY 2025-26 and FY/TY 2026-27.

Deliberately written separately from the vendored itr-wala engine (Path A) so the two
can catch each other's mistakes. It takes ALREADY-CLASSIFIED income (after salary
exemptions, house-property and Chapter VI-A deductions), walks the slabs, and prints
every intermediate step so a human can audit it.

Input JSON (all rupees):
{
  "fy": "2025-26",                 # or "2026-27"
  "regime": "new",                 # "new" | "old"
  "age": "regular",                # "regular" | "senior" (60-79) | "super_senior" (80+); old regime only
  "slab_income": 1850000,          # income taxed at slab rates, AFTER all deductions
                                   #   (salary after std deduction, interest, foreign dividends, STCG on foreign shares...)
  "dividends_in_slab": 20000,      # part of slab_income that is dividend (surcharge cap at 15%)
  "stcg_111a": 0,                  # listed equity / equity MF STCG with STT (20%)
  "ltcg_112a": 0,                  # listed equity LTCG with STT, GROSS (12.5% above 1.25L)
  "ltcg_112": 0,                   # other LTCG incl. foreign shares held > 24 months (12.5%, no indexation)
  "vda_or_winnings": 0,            # 30%, no basic-exemption absorption, no rebate
  "relief_89_90_91": 0,            # relief after cess, if any
  "prepaid_taxes": 0               # TDS + TCS + advance + self-assessment (for net payable)
}

Usage: python3 tax_check.py input.json [--json]   |   python3 tax_check.py --selftest
Rules sources: references/law-and-rates.md (and vendor/itr-wala/references/rates-fy20xx.md).
This script does NOT handle: non-residents, AMT, 115BBE, presumptive business,
interest 234A/B/C, fee 234F. Use the vendored engine for those.
"""
import json
import sys

LAKH = 100_000
CRORE = 100 * LAKH

# Slabs identical for FY 2025-26 and TY 2026-27 (Finance Act 2025; 2025 Act s.202 / FA 2026).
NEW_SLABS = [(4 * LAKH, 0.0), (8 * LAKH, 0.05), (12 * LAKH, 0.10), (16 * LAKH, 0.15),
             (20 * LAKH, 0.20), (24 * LAKH, 0.25), (float("inf"), 0.30)]
OLD_BASIC = {"regular": 2.5 * LAKH, "senior": 3 * LAKH, "super_senior": 5 * LAKH}
RULES = {
    "2025-26": {"new_rebate_limit": 12 * LAKH, "new_rebate_max": 60_000,
                "old_rebate_limit": 5 * LAKH, "old_rebate_max": 12_500, "ltcg_112a_exempt": 125_000},
    "2026-27": {"new_rebate_limit": 12 * LAKH, "new_rebate_max": 60_000,
                "old_rebate_limit": 5 * LAKH, "old_rebate_max": 12_500, "ltcg_112a_exempt": 125_000},
}


def old_slabs(age):
    b = OLD_BASIC[age]
    slabs = [(b, 0.0)]
    if b < 5 * LAKH:
        slabs.append((5 * LAKH, 0.05))
    slabs += [(10 * LAKH, 0.20), (float("inf"), 0.30)]
    return slabs


def slab_tax(income, slabs):
    tax, lower = 0.0, 0.0
    for upper, rate in slabs:
        if income > lower:
            tax += (min(income, upper) - lower) * rate
        lower = upper
    return tax


def round10(x):
    return int((x + 5) // 10 * 10)  # nearest ten, half up (s.288A/288B; 2025 Act s.516)


def core(d, slab_income, log):
    """Tax before surcharge/cess for a given slab_income (other inputs from d)."""
    r = RULES[d["fy"]]
    slabs = NEW_SLABS if d["regime"] == "new" else old_slabs(d.get("age", "regular"))
    basic = slabs[0][0]
    stcg, ltcg_a, ltcg_o, vda = (d.get(k, 0) for k in ("stcg_111a", "ltcg_112a", "ltcg_112", "vda_or_winnings"))
    total_income = slab_income + stcg + ltcg_a + ltcg_o + vda

    # Residents: unused basic exemption absorbs special-rate gains (highest rate first). Not VDA.
    unused = max(0.0, basic - slab_income)
    absorb_stcg = min(unused, stcg); unused -= absorb_stcg
    ltcg_a_taxable = max(0.0, ltcg_a - r["ltcg_112a_exempt"])
    absorb_o = min(unused, ltcg_o); unused -= absorb_o
    absorb_a = min(unused, ltcg_a_taxable); unused -= absorb_a

    t_slab = slab_tax(slab_income, slabs)
    t_111a = (stcg - absorb_stcg) * 0.20
    t_112a = (ltcg_a_taxable - absorb_a) * 0.125
    t_112 = (ltcg_o - absorb_o) * 0.125
    t_vda = vda * 0.30
    t_total = t_slab + t_111a + t_112a + t_112 + t_vda

    rebate = 0.0
    if d["regime"] == "new":
        if total_income <= r["new_rebate_limit"]:
            rebate = min(r["new_rebate_max"], t_slab)          # slab tax only (FA 2025)
        else:  # marginal relief: tax cannot exceed income above the limit; relief capped at slab tax
            excess = total_income - r["new_rebate_limit"]
            rebate = min(max(0.0, t_total - excess), t_slab)
    else:
        if total_income <= r["old_rebate_limit"]:
            rebate = min(r["old_rebate_max"], t_slab + t_111a + t_112)  # not against 112A / VDA
    if log is not None:
        log.update(total_income=total_income, basic_exemption=basic,
                   absorbed={"111A": absorb_stcg, "112": absorb_o, "112A": absorb_a},
                   ltcg_112a_after_exemption=ltcg_a_taxable,
                   tax_slab=t_slab, tax_111a=t_111a, tax_112a=t_112a, tax_112=t_112, tax_vda=t_vda,
                   tax_before_rebate=t_total, rebate_87a=rebate)
    return total_income, t_total - rebate, t_111a + t_112a + t_112


def surcharge_tier(d, total_income):
    """First Schedule Part III para A (and FA 2026 equivalent): 10% (>50L) and 15% (>1Cr) tiers are
    tested on TOTAL income; 25% (>2Cr) and 37% (>5Cr) tiers on total income EXCLUDING dividends and
    111A/112/112A gains. New regime caps at 25%. Returns (rate, lower_rate, threshold, measure)."""
    excl = total_income - d.get("dividends_in_slab", 0) - sum(
        d.get(k, 0) for k in ("stcg_111a", "ltcg_112a", "ltcg_112"))
    cap = 0.25 if d["regime"] == "new" else 0.37
    if total_income <= 50 * LAKH:
        return 0.0, 0.0, None, None
    if excl > 5 * CRORE and cap > 0.25:
        return 0.37, 0.25, 5 * CRORE, "excl"
    if excl > 2 * CRORE:
        return 0.25, 0.15, 2 * CRORE, "excl"
    if total_income > 1 * CRORE:
        return 0.15, 0.10, 1 * CRORE, "total"
    return 0.10, 0.0, 50 * LAKH, "total"


def surcharge_amount(d, tax, capped_cg_tax, slab_income, rate, log_notes):
    """Surcharge at `rate`, with tax on 111A/112/112A gains and dividends capped at 15%.
    Dividend share of slab tax = dividends x top marginal slab rate (dividend treated as the
    marginal income) — an approximation, flagged."""
    if rate == 0:
        return 0.0
    capped = 0.0
    if rate > 0.15:
        div = d.get("dividends_in_slab", 0)
        if div:
            slabs = NEW_SLABS if d["regime"] == "new" else old_slabs(d.get("age", "regular"))
            top = next(r for u, r in slabs if slab_income <= u)
            capped += min(div, slab_income) * top
            log_notes.append("dividend share of slab tax taken at top marginal rate for the 15% cap (approximation)")
        capped += capped_cg_tax
    return (tax - capped) * rate + capped * min(rate, 0.15)


def compute(d):
    log, notes = {}, []
    if d["fy"] not in RULES:
        raise SystemExit(f"fy {d['fy']} not supported — verify rates and add them first")
    slab_income = float(d.get("slab_income", 0))
    total_income, tax, capped = core(d, slab_income, log)
    ti_rounded = round10(total_income)
    rate, lower_rate, th, measure = surcharge_tier(d, total_income)
    sc = surcharge_amount(d, tax, capped, slab_income, rate, notes)
    mr = 0.0
    if sc and th is not None:
        # Marginal relief: tax+surcharge may not exceed (tax+surcharge at the threshold) + income above it.
        # The threshold income is reached by trimming non-dividend slab income only (CG/dividends kept),
        # which is the reading for the "excl" tiers; for "total" tiers the composition at the threshold
        # is not prescribed — the vendored engine shrinks all buckets proportionally instead.
        excl_now = total_income - d.get("dividends_in_slab", 0) - sum(
            d.get(k, 0) for k in ("stcg_111a", "ltcg_112a", "ltcg_112"))
        excess = (excl_now if measure == "excl" else total_income) - th
        trimmable = slab_income - d.get("dividends_in_slab", 0)
        slab_at_th = slab_income - min(excess, max(0.0, trimmable))
        _, tax_th, capped_th = core(d, slab_at_th, None)
        sc_th = surcharge_amount(d, tax_th, capped_th, slab_at_th, lower_rate, [])
        mr = max(0.0, min(sc, (tax + sc) - (tax_th + sc_th + excess)))
        if excess > trimmable:
            notes.append("marginal relief approximated: excess over threshold exceeds trimmable slab income")
        if measure == "total" and (capped or d.get("dividends_in_slab", 0)) and mr:
            notes.append("marginal relief with mixed income at a total-income tier: composition at threshold "
                         "is not prescribed; engine and this check may differ — cross-check with portal utility")
    sc_net = sc - mr
    cess = (tax + sc_net) * 0.04
    gross = tax + sc_net + cess
    relief = d.get("relief_89_90_91", 0)
    liability = max(0.0, gross - relief)
    net = liability - d.get("prepaid_taxes", 0)
    out = {"inputs": d, **log, "total_income_rounded_288A": ti_rounded,
           "tax_after_rebate": tax, "surcharge_rate": rate, "surcharge_before_relief": sc,
           "surcharge_marginal_relief": mr, "surcharge": sc_net, "cess_4pct": cess,
           "tax_plus_cess": gross, "relief_89_90_91": relief, "total_liability": round10(liability),
           "prepaid_taxes": d.get("prepaid_taxes", 0), "net_payable(+)/refund(-)": round10(net) if net >= 0 else -round10(-net),
           "notes": notes}
    return out


def fmt(o):
    rows = ["PATH-B TAX CHECK  (independent of vendored engine)",
            f"FY {o['inputs']['fy']}  regime={o['inputs']['regime']}  age={o['inputs'].get('age','regular')}",
            "-- inputs --"] + [f"  {k:<20} {v:>14,}" if isinstance(v, (int, float)) else f"  {k:<20} {v}"
                               for k, v in o["inputs"].items()] + ["-- computation --"]
    for k in ("total_income", "total_income_rounded_288A", "basic_exemption", "ltcg_112a_after_exemption",
              "tax_slab", "tax_111a", "tax_112a", "tax_112", "tax_vda", "tax_before_rebate", "rebate_87a",
              "tax_after_rebate", "surcharge_rate", "surcharge_before_relief", "surcharge_marginal_relief",
              "surcharge", "cess_4pct", "tax_plus_cess", "relief_89_90_91", "total_liability", "prepaid_taxes",
              "net_payable(+)/refund(-)"):
        v = o[k]
        rows.append(f"  {k:<28} {v:>14,.2f}" if isinstance(v, float) else f"  {k:<28} {v:>14,}")
    rows.append(f"  absorbed_basic_exemption     {o['absorbed']}")
    for n in o["notes"]:
        rows.append(f"  NOTE: {n}")
    return "\n".join(rows)


GOLDEN = [  # (input, expected total_liability) — hand-computed, see references/law-and-rates.md
    ({"fy": "2025-26", "regime": "new", "slab_income": 1_200_000}, 0),
    ({"fy": "2025-26", "regime": "new", "slab_income": 1_210_000}, 10_400),        # marginal relief: 10,000 + cess
    ({"fy": "2025-26", "regime": "new", "slab_income": 1_500_000}, 109_200),       # 1,05,000 + 4%
    ({"fy": "2025-26", "regime": "old", "slab_income": 1_000_000}, 117_000),       # 1,12,500 + 4%
    ({"fy": "2025-26", "regime": "old", "slab_income": 500_000}, 0),               # 87A old
    ({"fy": "2025-26", "regime": "new", "slab_income": 300_000, "ltcg_112a": 225_000}, 0),
    # 112A: 2.25L-1.25L=1L, fully absorbed by unused basic exemption (4L-3L) -> nil
    ({"fy": "2025-26", "regime": "new", "slab_income": 1_000_000, "stcg_111a": 300_000}, 104_000),
    # TI 13L > 12L: slab tax 40,000 + 111A 60,000 = 1,00,000; excess over 12L = 1,00,000 so no
    # marginal relief; + 4% cess = 1,04,000
    ({"fy": "2025-26", "regime": "new", "slab_income": 1_000_000, "stcg_111a": 220_000}, 45_760),
    # TI 12.2L: tax 40,000 + 44,000 = 84,000; excess 20,000 -> relief min(84,000-20,000, slab 40,000)
    # = 40,000 (rebate/marginal relief cannot reduce special-rate tax) -> 44,000 + 4% = 45,760
    ({"fy": "2026-27", "regime": "new", "slab_income": 2_400_000}, 312_000),       # 3,00,000 + 4%
    # Surcharge regressions (cross-checked against vendored engine, 2026-11-30):
    ({"fy": "2025-26", "regime": "new", "slab_income": 20_500_000, "ltcg_112a": 3_000_000}, 7_623_490),
    # 25% tier tested on income EXCLUDING 112A (2.05Cr > 2Cr); marginal relief 2,45,500 on 5L excess
    ({"fy": "2025-26", "regime": "old", "slab_income": 25_000_000, "dividends_in_slab": 500_000,
      "ltcg_112a": 2_000_000}, 9_770_960),
    ({"fy": "2025-26", "regime": "new", "slab_income": 10_100_000}, 3_055_520),   # 15% tier + marginal relief
]


def selftest():
    ok = True
    for inp, exp in GOLDEN:
        got = compute(dict(inp))["total_liability"]
        flag = "ok " if got == exp else "FAIL"
        ok &= got == exp
        print(f"{flag} {inp} -> {got} (expected {exp})")
    print("SELFTEST", "PASSED" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        sys.exit(selftest())
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0)
    data = json.load(sys.stdin if sys.argv[1] == "-" else open(sys.argv[1]))
    res = compute(data)
    print(json.dumps(res, indent=2, default=float) if "--json" in sys.argv else fmt(res))
