<p align="center">
  <img src="assets/banner.svg" alt="indian-ca: a senior Indian Chartered Accountant for your ITR, inside Claude Code" width="100%">
</p>

<p align="center">
  <a href="#install"><img src="https://img.shields.io/badge/Claude_Code-skill_%2B_plugin-D97757?logo=claude&logoColor=white" alt="Claude Code skill and plugin"></a>
  <img src="https://img.shields.io/badge/AY-2026--27-138808" alt="AY 2026-27">
  <img src="https://img.shields.io/badge/Tax_year-2026--27_(new_Act)-FF9933" alt="Tax year 2026-27 under the Income-tax Act 2025">
  <img src="https://img.shields.io/badge/python-stdlib_only-3776AB?logo=python&logoColor=white" alt="Python standard library only">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/Piyusinha/indian-ca-skill?color=0f1b33" alt="MIT license"></a>
  <a href="https://github.com/Piyusinha/indian-ca-skill/stargazers"><img src="https://img.shields.io/github/stars/Piyusinha/indian-ca-skill?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <b>Indian income tax return (ITR) help that checks its own work.</b><br>
  Form 16 · AIS / TIS · 26AS · RSU / ESPP · Schedule FA · FAST-DS 2026 · tax notices · old vs new regime
</p>

<p align="center">
  <a href="#what-it-does">What it does</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#install">Install</a> ·
  <a href="#use-it">Use it</a> ·
  <a href="#file-on-the-portal-with-claude-in-chrome">File with Chrome</a> ·
  <a href="#faq">FAQ</a>
</p>

---

**indian-ca** is a [Claude Code](https://claude.com/claude-code) skill that works like a careful Chartered Accountant
with thirty years of Indian personal-tax practice. Give it your **Form 16, AIS, 26AS, payslips, broker statements, a
filed ITR or a scary email from the Income Tax Department**. It reads them, reconciles them, **computes your tax twice by
two independent methods**, and tells you in plain words what to file, what's wrong, what it costs and what to do next.

It **prepares, reviews and drafts**. It **never submits a return, e-verifies, pays tax or accepts an adjustment for you**:
those are legal acts in your name, so they always stay with you.

> [!NOTE]
> Not legal or tax advice. It's a tool that helps you and your CA work faster and catch mistakes. For notices, scrutiny,
> large demands or anything you'll sign, have a qualified professional review it.

## What it does

| You bring | You get |
|---|---|
| 📄 Form 16, AIS/TIS, 26AS, payslips, bank & broker statements | A **computation of total income** in CA layout, **old and new regime side by side**, every figure traced to its document |
| 🧾 An ITR you already filed (PDF / JSON) | A **review**: what's missing or wrong, the ₹ impact, and whether to file a **revised return u/s 139(5)** |
| 🇺🇸 RSU / ESPP / US stocks (E\*TRADE, Morgan Stanley, Schwab, INDmoney, Vested) | **Capital gains** under Rule 115 (SBI TT buying rates, FIFO, sell-to-cover) and **Schedule FA** A2/A3 values per lot for the calendar year |
| 📬 A tax email or notice: 143(1), 139(9), 148A, 142(1), 245, CBDT nudges | A **triage card**: is it genuine, what it means, severity, the exact deadline with the arithmetic, what to do |
| ✍️ A proposed adjustment | A **point-by-point reply** (agree / disagree / partly agree) with a reconciliation annexure |
| 🌏 Foreign assets you forgot to disclose | Every legal route (**FAST-DS 2026**, revised return, ITR-U, the ₹20 lakh relief) with cost and exposure, then **one recommendation** |
| 🤔 "Old or new regime?", "Do I need to file?", advance tax | A recommendation with the ₹ under each option and the facts that would change it |

<p align="center">
  <img src="assets/triage-card.svg" alt="Example notice triage card for a 143(1)(a) proposed adjustment (fictional data)" width="85%">
  <br><sub>A notice triage card, the first thing you get for any department email (fictional example).</sub>
</p>

## How it works

```mermaid
flowchart TD
    A["📄 Your documents<br/>Form 16 · AIS · 26AS<br/>broker statements · filed ITR"] --> B["🗂️ Engagement gate<br/>year, Act, residency,<br/>regime, return type, deadline<br/>(one batch of questions)"]
    B --> C["🔎 Extract & trace<br/>every ₹ → document + field"]
    C --> D["⚖️ Reconcile<br/>TDS vs 26AS · salary vs AIS<br/>every AIS line explained"]
    D --> E["🧮 Compute twice<br/>Path A engine + Path B check"]
    E -->|agree within ₹10| F["📚 Law check<br/>right Act, section, rate"]
    E -->|differ| D
    F --> G["🕵️ Fresh reviewer<br/>reads as CPC, then as the AO"]
    G -->|FIX| C
    G -->|READY| H["✅ Deliverables<br/>computation · filing pack<br/>memo · notice reply"]
    H --> I["🙋 You submit,<br/>e-verify and pay"]

    style A fill:#eef2f8,stroke:#0f1b33,color:#0f1b33
    style E fill:#fff4e6,stroke:#f4a03a,color:#0f1b33
    style G fill:#fff4e6,stroke:#f4a03a,color:#0f1b33
    style H fill:#e8f7ee,stroke:#2fbf71,color:#0f1b33
    style I fill:#0f1b33,stroke:#0f1b33,color:#ffffff
```

<p align="center">
  <img src="assets/verification-loop.svg" alt="The six checks every figure passes: trace, reconcile, compute twice, law check, fresh reviewer, sign-off" width="100%">
</p>

### Which workflow runs

```mermaid
flowchart TD
    Q{"What did you bring?"} -->|"an email or notice"| A["A · Triage<br/>genuine? section, severity,<br/>deadline, next steps"]
    Q -->|"documents, a return to file or check"| B["B · Prepare or review a return<br/>computation, filing pack, ITR form & schedules"]
    Q -->|"RSUs, US stocks, foreign accounts"| C["C · Foreign assets<br/>Rule 115 gains, Schedule FA, FSI/TR, FTC,<br/>FAST-DS 2026 for past omissions"]
    Q -->|"a proposed adjustment"| D["D · Reply<br/>point-by-point, annexures,<br/>where and when to upload"]
    Q -->|"what should I do?"| E["E · Plan<br/>₹ under each option,<br/>one recommendation"]
```

## What it takes care of

- 🏛️ **Which law, which year.** The **Income-tax Act 2025** applies from 1 April 2026, but the **1961 Act** still governs
  **AY 2026-27** and earlier (s.536). Every position states the year and the Act, and gives both section numbers where you may meet either.
- 📎 **Documents over memory.** Every number maps to a document and a field, or is labelled as an assumption.
  Unknowns stay unknown and are never filled with 0 or a "typical" value.
- ⚖️ **Reconciliation before computation.** TDS against 26AS, salary against Form 16 and AIS, every AIS line explained,
  foreign tax credit capped correctly, Schedule FA covering every foreign account visible anywhere.
- 🧮 **Two-path computation.** A vendored, tested tax engine (Path A) and an independent re-derivation (Path B) must agree
  within ₹10. Slabs, 87A rebate with marginal relief, surcharge with marginal relief, cess, special-rate capital gains,
  s.89, 234A/B/C interest, 234F fee.
- 🕵️ **Independent review.** For anything to be filed or sent, a fresh reviewer reads the source documents (not the
  working) as CPC and then as the Assessing Officer, and returns **READY / FIX / HOLD**.
- 🪤 **The usual misses.** Schedule FA **A2 and A3**, lots sold during the year, calendar year vs financial year,
  Form 67 before claiming FTC, FSI/TR, Schedule AL above ₹1 crore, the belated-return regime lock, and a revised return
  that drops rows from the original.
- 🗓️ **Freshness.** Reference files carry a "last verified" date. Rates and deadlines that may have changed are re-checked
  against official sources before they're relied on, or marked unverified.
- 🔒 **Privacy.** PAN masked in files and chat (`ABCPXXXX4X`). No identifiers in web searches. AIS, 26AS and password-protected
  PDFs are decrypted **locally**, with you typing passwords at hidden prompts.
- 🧭 **Ethics.** The lowest *legal* tax, never a fabricated one. It won't help hide income or game a disclosure scheme.

## Install

You need [Claude Code](https://claude.com/claude-code) and Python 3 (standard library only, nothing to `pip install`).

**As a plugin (recommended).** Inside Claude Code:

```text
/plugin marketplace add Piyusinha/indian-ca-skill
/plugin install indian-ca@indian-ca-skill
```

**Or copy the skill by hand:**

```bash
git clone https://github.com/Piyusinha/indian-ca-skill.git
mkdir -p ~/.claude/skills
cp -R indian-ca-skill/skills/indian-ca ~/.claude/skills/
```

Restart Claude Code. The skill loads by itself whenever you mention ITR, Form 16, AIS, a tax notice and so on, or call it
directly: `/indian-ca` (manual install) or `/indian-ca:indian-ca` (plugin).

<details>
<summary><b>Check it works</b> (optional, about 10 seconds)</summary>

```bash
cd ~/.claude/skills/indian-ca            # or the plugin's install folder
python3 vendor/itr-wala/scripts/test_tax_engine.py   # Path A engine tests
python3 scripts/tax_check.py --selftest              # Path B golden cases
python3 scripts/schedule_fa.py --selftest            # Schedule FA
python3 scripts/foreign_cg.py --selftest             # foreign-share capital gains
```

</details>

## Use it

Make a private folder for the tax year, put your documents in it, start Claude Code there and ask in plain words:

```text
Review my filed ITR against my Form 16 and AIS. What's wrong, and what tax do I owe?
I got this email from CPC (pasted below). Is it real, and what do I do?
I have RSUs at E*TRADE / Morgan Stanley. Work out my capital gains and Schedule FA for AY 2026-27.
Old or new regime for me this year?
I never reported my US shares in Schedule FA for 3 years. What are my options under FAST-DS 2026?
```

It first confirms the basics in **one** batch of questions (year, residential status, regime, return type, deadline),
lists the documents it still needs with exact download paths, and then works. Long deliverables (computation, filing
pack, client memo, notice reply) are written as files in your folder.

## File on the portal with Claude in Chrome

With the Claude in Chrome browser extension connected to Claude Code, Claude can fill your return on
**incometax.gov.in** from the filing pack, and you keep the final say.

```mermaid
sequenceDiagram
    autonumber
    actor You
    participant C as Claude + indian-ca
    participant P as e-filing portal
    You->>P: Sign in (password and OTP: always you)
    C->>P: Open the right form: new, or revised u/s 139(5)
    C->>P: Fill each schedule from the filing pack
    C->>P: Proceed to Validation
    P-->>C: Errors, if any
    C->>P: Fix and validate again, until clean
    C-->>You: Stops at the preview: final figures to check
    You->>P: Pay (if due), submit and e-verify
```

> [!TIP]
> For a **revised return**, ask it to carry over **every** row of the original first (Schedule FA A2/A3, FSI/TR, salary
> breakups) and then apply the corrections. A revised return replaces the original completely, and the portal doesn't
> always carry rows forward.

## What's inside

```text
skills/indian-ca/
├── SKILL.md                  how the CA works: ground rules, engagement gate, workflows A–E, verification loop
├── references/
│   ├── law-and-rates.md      which Act, 1961↔2025 section map, slabs, rebate, surcharge, CG, forms, due dates, interest
│   ├── foreign-assets.md     Schedule FA / FSI / TR, Form 67, RSU/ESPP, India–US DTAA, FAST-DS 2026, Black Money Act
│   ├── notices.md            common notices: deadlines, portal paths, reply templates, appeals, refunds
│   ├── document-checklist.md what to download and from where, by situation
│   └── practice-notes.md     authority matrix, AIS triage, pre-filing checklist, red flags, known traps
├── scripts/
│   ├── two_path.py           runs both computations and compares them (must AGREE)
│   ├── tax_check.py          Path B: independent tax computation
│   ├── schedule_fa.py        Schedule FA A2/A3 values, FAST-DS valuation
│   └── foreign_cg.py         capital gains on foreign shares (Rule 115, FIFO, sell-to-cover)
└── vendor/itr-wala/          Path A tax engine + AIS / 26AS / PDF decryption tools (MIT, pinned)
evals/                        test cases: belated-return regime lock · FAST-DS for RSUs · a 143(1)(a) dividend notice
```

Run the evals with `claude plugin eval .` from the repo folder.

## FAQ

<details>
<summary><b>Can it file my ITR for me?</b></summary>

No, by design. It prepares everything and, with Claude in Chrome, can fill the portal up to the preview. Submitting,
e-verifying, paying tax and accepting or disagreeing with an adjustment are legal acts in your name, so you do them.
</details>

<details>
<summary><b>Where does my data go?</b></summary>

Your documents stay in the folder you work in. Claude reads them in your Claude Code session; the skill keeps PAN masked
in its files, never puts identifiers into web searches, and decrypts AIS / 26AS / protected PDFs locally.
</details>

<details>
<summary><b>Which ITR forms and years does it cover?</b></summary>

Individual residents: ITR-1, ITR-2 and ITR-3 selection with the schedules each needs, for **FY 2025-26 (AY 2026-27)** under
the 1961 Act and **tax year 2026-27** under the Income-tax Act 2025. Original, belated (139(4)), revised (139(5)) and updated
(ITR-U) returns are covered, with ITR-U additional tax done by hand from the references.
</details>

<details>
<summary><b>I have RSUs from a US employer. Does it handle Schedule FA properly?</b></summary>

Yes: the perquisite at vest via payroll, cost basis at vest-date FMV, foreign shares treated as unlisted for Indian CG,
Rule 115 exchange rates, FIFO lots, sell-to-cover, and Schedule FA for the calendar year with **both** A2 (the brokerage
account) and A3 (each lot), including lots sold during the year. US dividend withholding is credited via Form 67 + FSI/TR.
</details>

<details>
<summary><b>NRI or RNOR?</b></summary>

It works out residential status first and flags NR/RNOR edge cases for a professional. The vendored engine is resident-only,
so non-resident computations are done by hand from the references, and it says so.
</details>

## Scope and limits

- Built for **resident individuals**; NR/RNOR, ITR-U additional tax and some foreign-tax-credit edge cases are handled by
  hand from the references, and the deliverable says so.
- Rates, thresholds and deadlines are verified as of the dates in each reference file. Re-check anything time-sensitive.
- It escalates, and says a professional should sign off on: 142(1), 143(2), 148A/148, penalty or prosecution notices,
  search/survey, demands above about ₹5 lakh, Black Money Act matters, appeals and residency edge cases.

## Credits

- Path A tax engine and the AIS / 26AS tools: [karanb192/itr-wala](https://github.com/karanb192/itr-wala) (MIT), vendored
  at a pinned commit (see `skills/indian-ca/vendor/itr-wala/VENDORED.txt`).

## License

MIT. See [LICENSE](LICENSE). The vendored engine keeps its own MIT license.

<sub>Keywords: income tax India, ITR filing, ITR-2, Form 16, AIS, TIS, 26AS, revised return 139(5), updated return ITR-U,
Schedule FA, foreign assets, RSU tax India, ESPP, E*TRADE, Morgan Stanley, INDmoney, Vested, FAST-DS 2026, Black Money Act,
143(1) intimation, 139(9) defective return, 148A notice, old vs new tax regime, 115BAC, advance tax, 234B, 234C, Form 67,
foreign tax credit, DTAA, capital gains, Income-tax Act 2025, CA, chartered accountant, AI tax assistant, Claude Code skill.</sub>
