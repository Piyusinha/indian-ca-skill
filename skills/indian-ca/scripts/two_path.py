#!/usr/bin/env python3
"""Two-path tax verification.

Runs the vendored itr-wala engine (Path A) on an engine input JSON, then re-derives the
liability with the independent scripts/tax_check.py (Path B) from the engine's own head-wise
classification, and compares per regime. Path B re-does all slab/rebate/surcharge/cess
arithmetic independently; it does NOT re-check classification (that is the reconciliation
step's job). Differences above Rs 10 are printed with both breakdowns — investigate before
presenting any figure.

Usage: python3 two_path.py engine_input.json [--json]      (use - to read the input from stdin)
--json prints one machine-readable object: {"status", "regimes": [{regime, status, path_a, path_b,
diff, unmapped, warnings, notes, engine}]}. Per-regime status is AGREE, DIFFER or NOT_CHECKED
(special income Path B could not map). Anything other than AGREE counts as not agreed.
Exit code 0 = every regime computed is AGREE; 1 = DIFFER or NOT_CHECKED anywhere; 2 = error.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, "..", "vendor", "itr-wala", "scripts", "tax_engine.py")
CHECK = os.path.join(HERE, "tax_check.py")
SECTION_KEY = {"111A": "stcg_111a", "112A": "ltcg_112a", "112 ": "ltcg_112", "112 LTCG": "ltcg_112",
               "s.112 ": "ltcg_112", "VDA": "vda_or_winnings", "115BBH": "vda_or_winnings",
               "winnings": "vda_or_winnings", "115BB": "vda_or_winnings"}


def run(cmd, payload):
    p = subprocess.run([sys.executable, "-E", "-s", *cmd], input=json.dumps(payload),
                       capture_output=True, text=True)
    if p.returncode not in (0, 1) or not p.stdout.strip():
        raise SystemExit(f"error running {cmd[0]}: {p.stderr or p.stdout}")
    return json.loads(p.stdout)


def special_key(section):
    for k, v in SECTION_KEY.items():
        if k in section:
            return v
    return None


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    as_json = "--json" in sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__); return 0
    inp = json.load(sys.stdin if args[0] == "-" else open(args[0]))
    log = (lambda *a, **k: None) if as_json else print
    results = []
    out = run([ENGINE, "-", "--json"], inp)
    fy = out.get("fy") or inp.get("financial_year")
    worst = 0
    for regime in ("new", "old"):
        r = out.get(regime)
        if not r or "tax" not in r:
            continue
        t = r["tax"]
        chk = {"fy": fy, "regime": regime, "age": {"senior": "senior", "super_senior": "super_senior"}.get(
            inp.get("age_category"), "regular"), "slab_income": t["slab_income"],
            "dividends_in_slab": inp.get("income", {}).get("other_sources", {}).get("dividends", 0),
            "relief_89_90_91": t.get("relief_89", 0)}
        unmapped = []
        for s in t.get("special", []):
            k = special_key(s["section"])
            if k:
                chk[k] = chk.get(k, 0) + s["income"]
            else:
                unmapped.append(s["section"])
        b = run([CHECK, "-", "--json"], chk)
        a_val, b_val = t["total_tax_liability"], b["total_liability"]
        diff = abs(a_val - b_val)
        worst = max(worst, diff)
        status = "AGREE" if diff <= 10 else "DIFFER"
        if status == "AGREE" and unmapped:
            status = "NOT_CHECKED"
        results.append({"regime": regime, "status": status, "path_a": a_val, "path_b": b_val, "diff": diff,
                        "unmapped": unmapped, "warnings": list(r.get("warnings", []) or []),
                        "notes": list(b.get("notes", [])), "engine": t,
                        # Path A's wider result (not re-checked by Path B): income totals and 234A/B/C/F.
                        "totals": {"gross_total_income": r.get("gross_total_income"), "total_income": r.get("total_income"),
                                   "deductions_total": r.get("deductions_total"), "heads": r.get("heads"),
                                   "interest_and_fees": r.get("interest_and_fees")}})
        log(f"[{regime}] Path A engine = {a_val:,}   Path B check = {b_val:,}   -> {status} (diff {diff:,})")
        for w in r.get("warnings", []) or []:
            log(f"    engine warning: {w}")
        for n in b.get("notes", []):
            log(f"    check note: {n}")
        if unmapped:
            log(f"    NOT CHECKED by Path B (unmapped special income): {unmapped} -> counts as not agreed")
        if diff > 10:
            log("    Path A:", json.dumps(t))
            log("    Path B:", json.dumps({k: v for k, v in b.items() if k != 'inputs'}, default=float))
    ok = bool(results) and all(x["status"] == "AGREE" for x in results)
    if as_json:
        print(json.dumps({"status": "AGREE" if ok else ("NO_RESULT" if not results else "NOT_AGREED"),
                          "worst_diff": worst, "regimes": results}, default=float))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
