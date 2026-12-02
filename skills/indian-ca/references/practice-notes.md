# Practice notes — review checklists, authority rules, common errors

Distilled from 30 years of how careful Indian practices work, cross-checked against the best open-source ITR skills (itr-wala, file-itr, india-itr-copilot, itr-prep-skill, itr-filing-skill, openaccountants) and ICAI/Taxscan checklists. Research file: 2026-11-30.

## 1. Which document wins (authority matrix)

| Question | Authoritative source | Everything else is… |
|---|---|---|
| TDS / TCS credit | **Form 26AS** (never claim TDS not in 26AS) | AIS/Form 16 corroborate |
| Salary | Form 16 Part B (each employer) — rebuild combined salary yourself when there were two employers (later employer often uses the earlier one's *gross*, not net-of-exemption) | AIS salary line is a completeness check |
| Capital gains (Indian) | Broker / RTA **Tax P&L** | AIS shows sale *consideration*, not gain — completeness check only |
| Capital gains (foreign) | Broker trade confirmations + vest/purchase FMV (cost) | — |
| Interest | Bank interest certificate | AIS rounding differences are common |
| Double-reported securities / interest in AIS | **TIS** derived value (de-duplicated; it drives pre-fill) | — |
| Foreign assets known to the department | AIS **Foreign Assets Information** | — |
| What was actually filed | The filed ITR JSON/PDF and the 143(1) intimation | Client's memory |

## 2. AIS delta triage (first matching rule wins; anything unmatched = INVESTIGATE)

| Pattern | Label |
|---|---|
| \|delta\| ≤ ₹1, or ≤ 0.5% on interest | EXPECTED |
| Dividend dated within 45 days of the books date across FY boundary | EXPECTED (timing) — note it |
| Capital-gains "sale value" in AIS | INFORMATIONAL — tie to P&L proceeds, not gain |
| Two identical AIS rows (same payer, amount, date) | LIKELY-AIS-ERROR → AIS feedback "duplicate" |
| Row belongs to a joint holder / another PAN | LIKELY-AIS-ERROR → feedback "not pertaining" |
| **AIS names a payer/bank/broker with no matching source document** | **INVESTIGATE — the highest-value catch (forgotten account/income)** |
| TDS in 26AS with no matching income in the return | INVESTIGATE — find the income (Rule 37BA: credit follows income) |
| LRS / TCS 206C(1G) rows | Not income — but a **foreign-asset signal**: check Schedule FA/AL |
| SFT-005/006 high-value cash/deposits | Not income — explain source |
| Buyback between 1-Oct-2024 and 31-Mar-2026 | Deemed dividend (Schedule OS) + capital loss row |
| 244A refund interest | Taxable interest in OS for the year received |

Every AIS/TIS line ends up **either in the return or explained** (duplicate / not mine / AIS feedback raised). Income missing from AIS is still declared.

Write each break as one sentence: *⟨source⟩ ⟨did what⟩ because ⟨reason⟩* + owner (client / deductor / AIS feedback / us) + action.

## 3. Pre-filing structural checklist (pass/fail table in every return pack)

- [ ] Right ITR form (ITR-1 barred by: capital gains beyond 112A ≤ ₹1.25L, foreign assets/income, director, unlisted shares, > ₹50L income, agricultural > ₹5,000, etc. — confirm in `vendor/itr-wala/references/form-selector.md`)
- [ ] Regime flag matches the computation; belated return → new regime only; business income → Form 10-IEA history checked
- [ ] Exactly one standard deduction across employers (₹75k new / ₹50k old)
- [ ] Chapter VI-A ≤ GTI; only regime-valid deductions; 80C total ≤ ₹1.5L across employers; 80CCD(2) within 14%/10% of basic+DA
- [ ] 24(b) self-occupied interest aggregate cap ₹2L (old); no HP loss set-off in new regime
- [ ] HRA = least of three limbs; landlord PAN if rent > ₹1L/yr
- [ ] 87A not applied against special-rate tax (111A/112/112A/VDA) from AY 2026-27; slab-only income compared to ₹12L for eligibility nuances per engine
- [ ] 112A ₹1.25L exemption applied once, aggregate; pre/post 23-Jul-2024 split where relevant
- [ ] Holding period derived from dates (one day short = short-term)
- [ ] Quarterly breakup of dividends and capital gains sums to annual (234C)
- [ ] Schedule AL if total income > ₹1 crore (AY 2026-27 threshold — verify)
- [ ] **Schedule FA (A1/A2/A3 as applicable) if ROR with any foreign asset at any time in the calendar year; FSI + TR + Form 67 if foreign income/tax**
- [ ] Losses carried forward only if return filed by due date
- [ ] TDS claimed ≤ 26AS; TCS (27D) claimed; self-assessment challan CIN entered if tax was payable
- [ ] Bank account pre-validated and nominated for refund
- [ ] After the user fills the portal: **download the portal-generated JSON before submitting** and diff it field-by-field against the pack (±₹10)

## 4. Truthful-filing red flags (flag and ask; don't refuse outright)

- Salary dressed as consulting (194J from a single fixed monthly payer).
- An AIS/26AS entry the client wants left off.
- HRA with no genuine landlord (relative, cash, no bank trail, no PAN above ₹1L).
- Holding period that "just" qualifies as long-term — check dates exactly.
- 80G/80GGC donations to unrecognised political parties or with cash-back — CBDT has run campaigns on exactly this.
- Undocumented deductions "everyone claims".

Explain the cost plainly: under-reporting penalty 50% of tax, misreporting 200% (s.270A / 2025 Act s.439), plus interest — and that the department now matches AIS, CRS/FATCA and LRS data automatically.

## 5. Missed reliefs to ask about every time

s.89 arrears relief (Form 10E before the return) · foreign tax credit (Form 67) · brought-forward losses from last year's Schedule CFL · 80CCD(2) employer NPS in the new regime · 244A interest shown separately · TCS on LRS as a credit · rebate/marginal relief near ₹12L.

## 6. Known calculation traps (regression list — the scripts test these)

- Tax on total income must be computed on income rounded to ₹10 (s.288A / 2025 Act s.516).
- 24(b) ₹2L cap is aggregate across self-occupied houses, not per house.
- 234F fee applies when income before Chapter VI-A exceeds the basic exemption, even if taxable income is nil.
- House-property loss allocation must not eat into gains inside the 112A exemption.
- Surcharge: 25%/37% tiers are tested on income **excluding** dividends and 111A/112/112A gains; capped-at-15% rule for those incomes; marginal relief at each threshold. (Caught by the two-path check on 2026-11-30.)
- 87A marginal relief near ₹12L cannot reduce special-rate tax.

## 7. Notice replies — senior-practice habits

- One row per proposed variance: CPC value, return value, evidence, verdict (Agree / Disagree — already offered at Schedule X row Y / Disagree — source wrong / Partly agree with ₹ split). **Never agree to an item just to make the notice go away** — agreeing to income already offered taxes it twice.
- Check the same item in earlier and later years before replying.
- Seek adjournment before the deadline, never after; diary every deadline with a 3–5 working-day buffer.
- Keep acknowledgements, screenshots and the submitted PDF.

## 8. Reviewer pass (what the independent reviewer returns)

1. Coverage table: figures found / checked / matched / wrong / unverified — never claim a full review from a sample.
2. Findings: `field | return value | reviewer value | evidence | ₹ impact | over/under-reporting | severity`.
3. Verdict: **READY / FIX / HOLD**. FIX loops back (max 2 rounds), then HOLD with open items listed.
