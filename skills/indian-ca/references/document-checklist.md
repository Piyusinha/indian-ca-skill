# Document checklist — what to ask for, and where the client downloads it

Ask in **one batch**, after reading whatever the client has already given you (never ask for a fact you can extract). Name the exact report and the exact portal path. Mark each item `missing / provided / reviewed / not_applicable` in the engagement file.

For the core domestic documents (AIS, TIS, Form 26AS, Form 16, broker P&L, interest certificates, rent/HRA, 80C/80D proofs) and **how to decrypt them locally**, read `vendor/itr-wala/references/documents-guide.md` — it is detailed and tested. Use its decryption scripts (`vendor/itr-wala/scripts/decrypt_ais.py`, `decrypt_pdf.py`, `unzip_26as.py`, `parse_26as.py`, `extract_tis.py`). Never send a tax file to a web decryption tool.

PDF passwords: department PDFs (intimations, AIS/TIS PDF, 26AS) normally open with **PAN in lowercase + DOB as DDMMYYYY**. Ask the client to type it at the script's hidden prompt or decrypt it themselves; never ask them to paste DOB/PAN into chat if a local prompt can take it.

## 1. Always (any engagement)

| Document | Where | Why |
|---|---|---|
| Filed ITR — **full form PDF**, not just the acknowledgement, plus the JSON if available | e-File → Income Tax Returns → View Filed Returns → (year) → Download Form / Download JSON | What was actually reported; schedules present/absent |
| ITR-V / acknowledgement and e-verification status | same screen | Return validity; 30-day e-verify rule |
| 143(1) intimation for that year | Email from intimations@cpc.incometax.gov.in (password PDF) or View Filed Returns → Intimation | CPC's computation; mismatches already adjusted |
| AIS (JSON preferred) + TIS | AIS tab | Department's view of income; nudge source |
| Form 26AS | e-File → Income Tax Returns → View Form 26AS | TDS/TCS/challans — the only basis for credit |
| Pending Actions screenshots | Dashboard → Pending Actions → e-Proceedings / Compliance Portal / Response to Outstanding Demand | Live notices and campaigns not sent by email |

## 2. Notice / communication engagements (add)

- The notice/email itself with full headers (for authenticity), the DIN, and the issue date.
- Any previous replies + acknowledgements, and the e-Proceedings / Compliance Portal history for that item.
- Everything the notice refers to (e.g. the AIS line, the SFT code, the proposed adjustment table).

## 3. Salaried (add)

- Form 16 Part A + B **from every employer** in the year (ask employment history first: how many employers, any gaps, any overlap), Form 12BA (perquisites, incl. ESOP/RSU), payslips for months with RSU vests/ESPP purchases and March.
- Form 12BB / investment proofs only if the old regime is in play.
- Form 10E acknowledgement if s.89 arrears relief is claimed (must precede the return).

## 4. Foreign assets / foreign income (add — the usual gaps)

Per **calendar year** for Schedule FA (CY = AY − 1, e.g. AY 2026-27 → CY 2025), and the full history from first acquisition for any disclosure scheme or past-year fix.

| Document | Where | Used for |
|---|---|---|
| Employer equity-plan statements: release/vest confirmations, ESPP purchase confirmations, sell-to-cover trade confirmations, annual + December statements | E*Trade/Morgan Stanley at Work, Schwab Equity Award Center, Fidelity NetBenefits → Documents / Tax documents / Activity export (CSV) | A2 account, A3 lots, initial value = vest/purchase FMV, sales |
| Full activity export (CSV) from first acquisition to today | same; INDmoney/Vested → US Stocks → Account statements / Transaction history | `scripts/schedule_fa.py` input |
| Holdings statement as on 31-Dec of each CY and on **31-Mar-2026** (FAST-DS) | broker statements | Closing values; FAST-DS valuation |
| Form 1042-S / dividend statements with US withholding; W-8BEN on file | broker tax documents | Gross dividends, foreign tax credit |
| Form 67 acknowledgements for each year FTC was claimed | e-File → Income Tax Forms → View Filed Forms | FTC validity |
| LRS remittance advices (Form A2), bank debit advices, **Form 27D** (TCS certificates) | remitting bank / INDmoney | Source of funds for bought shares; TCS credit; Schedule AL |
| Any foreign bank account statements from opening | the bank | Schedule FA A1; FAST-DS bank valuation = aggregate deposits |
| **AIS → Foreign Assets Information (FAI)** report | AIS portal (from Jul 2026) | Exactly what the department knows (CRS/FATCA) |
| Days in India per FY (passport/travel log) | client | Residential status — decides whether Schedule FA applies at all |
| Exchange rates: SBI TT buying rate for each relevant date; RBI reference rate for 31-Mar-2026 | SBI forex card-rate archives (third-party archives exist — note which one); RBI reference-rate archive | `--fx` file for the script; FAST-DS |
| Daily closing prices for each held symbol across the CY (for peak value); 31-Mar-2026 high/low | broker export or a market-data source (note which) | `--prices` / `--quotes` |

## 5. Capital gains (add)

- Broker **Tax P&L / capital-gains statement** for the FY (Zerodha Console, Groww, etc.) with scrip-wise buy/sell dates and grandfathered FMV (31-Jan-2018) where relevant; mutual-fund CAS (CAMS/KFintech) with capital-gains report.
- For foreign shares: lot-wise acquisition date, cost (vest FMV for RSU), sale date and proceeds, and the exchange rate convention used.
- Prior-year ITR Schedule CFL for brought-forward losses.

## 6. Past-year fixes (revised / updated return / disclosure scheme)

- Every filed ITR (full PDF/JSON) for each affected year, its 143(1) intimation, and any notices for those years.
- Challans for tax already paid (self-assessment, advance tax).
- Proof that income was taxed (Form 16/12BA showing RSU perquisite; Schedule OS/CG lines) — this decides FAST-DS Category 2 vs 1.

## 7. Engagement file hygiene

Keep a private working folder per client and year (`docs/`, `work/`, `output/`). Keep decrypted files there with owner-only permissions; never commit them to git. Record what the client confirmed and when (communication log). Retain working papers at least 8 years where foreign assets are involved (Black Money Act exposure has no short limitation).
