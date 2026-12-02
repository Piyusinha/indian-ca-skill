# indian-ca — a senior Indian CA for your personal income tax, inside Claude Code

`indian-ca` is a [Claude Code](https://claude.com/claude-code) skill that works like a careful
Chartered Accountant with three decades of personal-tax practice. Drop in your Form 16, AIS,
26AS, broker statements, a filed return or a tax email. It reads them, reconciles them, computes your
tax **twice by two independent methods**, and tells you in plain words what to file, what's wrong
and what to do next.

It **prepares, reviews and drafts**. It **never submits a return, e-verifies, pays tax or accepts
an adjustment for you**. Those are legal acts in your name, so they always stay with you.

> Not legal or tax advice. It's a tool to help you and your CA work faster and catch mistakes.
> For notices, scrutiny, large demands or anything you'll sign, have a qualified professional review it.

---

## What it does

| You bring | You get |
|---|---|
| Form 16, AIS/TIS, 26AS, payslips, bank/broker statements | A **computation of total income** in CA layout, both regimes side by side, every figure traced to its document |
| A return you already filed (ITR PDF / JSON) | A **review**: what's missing or wrong, the ₹ impact, and whether to revise |
| RSU / ESPP / US stocks (E*TRADE, Morgan Stanley, INDmoney, Vested) | **Capital gains** under Rule 115 (SBI TT buying rates, FIFO, sell-to-cover) and **Schedule FA** A2/A3 values per lot for the calendar year |
| A tax email or notice (143(1), 139(9), 148A, 142(1), 245, CBDT nudges…) | A **triage card**: is it genuine, what it means, severity, exact deadline (with the arithmetic), what to do |
| A proposed adjustment | A **point-by-point reply** draft (agree / disagree / partly), with a reconciliation annexure |
| Past foreign-asset omissions | Every legal route (FAST-DS 2026, revised return, ITR-U, the ₹20 lakh relief) with cost and exposure, then **one recommendation** |
| "Old or new regime?", "Do I need to file?", advance tax | A recommendation with the ₹ under each option and the facts that would change it |

## What it takes care of

- **Which law, which year.** The Income-tax Act 2025 applies from 1 April 2026, but the 1961 Act still governs
  AY 2026-27 and earlier (s.536). Every position states the year and the Act, and gives both section numbers where you may meet either.
- **Documents over memory.** Every number comes from a document and a field, or is clearly labelled as an assumption.
  Unknowns stay unknown and are never filled with 0 or a "typical" value.
- **Reconciliation before computation.** TDS against 26AS, salary against Form 16 and AIS, every AIS line explained,
  foreign tax credit capped correctly, and Schedule FA covering every foreign account visible anywhere.
- **Two-path computation.** A vendored, tested tax engine (Path A) and an independent re-derivation (Path B) must
  agree within ₹10, or the gap is explained before anything is shown.
- **Independent review.** For anything to be filed or sent, a fresh reviewer reads the source documents (not the
  working) as CPC and then as the Assessing Officer, and returns READY / FIX / HOLD.
- **The usual misses.** Schedule FA A2 *and* A3, lots sold during the year, calendar year vs financial year, Form 67
  before claiming FTC, FSI/TR, AL above ₹1 crore, s.234A/B/C interest, the belated-return regime lock.
- **Freshness.** Reference files carry a "last verified" date. Rates and deadlines that may have changed are re-checked
  against official sources before they're relied on, or marked unverified.
- **Privacy.** PAN is masked in files and chat. Identifiers never go into web searches. Tax PDFs and AIS files are decrypted
  locally with the bundled scripts; you type passwords at hidden prompts.
- **Ethics.** It aims for the lowest *legal* tax, never a fabricated one. It won't help hide income or game a disclosure
  scheme. It flags red flags and asks.

## Install

You need [Claude Code](https://claude.com/claude-code) and Python 3 (standard library only, no `pip install`).

**As a plugin (recommended)**, inside Claude Code:

```
/plugin marketplace add Piyusinha/indian-ca-skill
/plugin install indian-ca@indian-ca-skill
```

**Or copy the skill by hand:**

```bash
git clone https://github.com/Piyusinha/indian-ca-skill.git
mkdir -p ~/.claude/skills
cp -R indian-ca-skill/skills/indian-ca ~/.claude/skills/
```

Restart Claude Code. The skill loads on its own whenever you mention ITR, Form 16, AIS, a tax notice and so on.
You can also call it directly: `/indian-ca` (manual install) or `/indian-ca:indian-ca` (plugin).

**Check it works** (optional, about 10 seconds):

```bash
cd ~/.claude/skills/indian-ca            # or the plugin's install folder
python3 vendor/itr-wala/scripts/test_tax_engine.py   # Path A engine tests
python3 scripts/tax_check.py --selftest              # Path B golden cases
python3 scripts/schedule_fa.py --selftest            # Schedule FA
python3 scripts/foreign_cg.py --selftest             # foreign-share capital gains
```

## Use it

Make a private folder for your tax year, put your documents in it, start Claude Code there and ask:

```
Review my filed ITR against my Form 16 and AIS. What's wrong, and what tax do I owe?
I got this email from CPC (pasted). Is it real, and what do I do?
I have RSUs at E*TRADE / Morgan Stanley. Work out my capital gains and Schedule FA for AY 2026-27.
Old or new regime for me this year?
```

It first confirms the basics in **one** batch of questions (year, residential status, regime, return type,
deadlines), lists the documents it still needs with exact download paths, and then works.
Long deliverables (computation, filing pack, memo) are written as files in your folder.

### Filing on the portal with Claude in Chrome (optional)

With the Claude in Chrome browser extension connected to Claude Code, Claude can fill the return on
incometax.gov.in from the filing pack:

1. **You** sign in, including password and OTP. Claude never handles your password or OTP.
2. Claude opens the right form (new / revised u/s 139(5)), fills each schedule from the pack, runs
   **Proceed to Validation** and fixes what the portal flags.
3. Claude stops at the preview. **You** check it, then pay (if needed), submit and e-verify yourself.

For a **revised return**, ask it to carry over *every* row of your original return (Schedule FA A2/A3,
FSI/TR, salary breakups) before adding corrections. A revised return replaces the original completely.

## What's inside

```
skills/indian-ca/
  SKILL.md                    how the CA works: ground rules, engagement gate, workflows, verification loop
  references/
    law-and-rates.md          which Act, 1961↔2025 section map, slabs, rebate, surcharge, CG, forms, due dates, interest
    foreign-assets.md         Schedule FA/FSI/TR, Form 67, RSU/ESPP, India–US DTAA, FAST-DS 2026, Black Money Act
    notices.md                every common notice: deadline, portal path, reply templates, appeals, refunds
    document-checklist.md     what to download and from where, by situation
    practice-notes.md         authority matrix, AIS triage, pre-filing checklist, red flags, known traps
  scripts/
    two_path.py               runs both computations and compares them (must AGREE)
    tax_check.py              Path B: independent tax computation
    schedule_fa.py            Schedule FA A2/A3 values, FAST-DS valuation
    foreign_cg.py             capital gains on foreign shares (Rule 115, FIFO, sell-to-cover)
  vendor/itr-wala/            Path A tax engine + AIS/26AS/PDF decryption tools (MIT, pinned)
evals/                        test cases: belated-return regime lock, FAST-DS for RSUs, a 143(1)(a) dividend notice
```

Run the evals with `claude plugin eval .` from the repo folder.

## Scope and limits

- **Residents**: individual returns for **FY 2025-26 (AY 2026-27)** and **tax year 2026-27**. NR/RNOR,
  ITR-U additional tax and foreign tax credit edge cases are handled by hand from the references, and it says so.
- Rates, thresholds and deadlines are verified as of the dates noted in each reference file. Re-check anything time-sensitive.
- It escalates (and says a professional should sign off on) 142(1), 143(2), 148A/148, penalty or prosecution notices,
  search/survey, demands above about ₹5 lakh, Black Money Act matters, appeals and residency edge cases.

## Credits

- Path A tax engine and the AIS/26AS tools: [karanb192/itr-wala](https://github.com/karanb192/itr-wala) (MIT),
  vendored at a pinned commit (see `skills/indian-ca/vendor/itr-wala/VENDORED.txt`).

## License

MIT. See [LICENSE](LICENSE). The vendored engine keeps its own MIT license.
