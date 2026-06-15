---
name: stock-analysis
description: Analyze a stock as an investment using Peter Lynch's methodology (category, PEG/PEGY valuation, 13 qualitative ingredients), an AI-tailwind filter, and Swiss-broker viability (neon, Swissquote, finanzen.net Zero). Pulls live data from Yahoo Finance. Use when the user wants to evaluate a stock or ticker, asks "should I invest in X", "analiza esta acción", "analiza TSMC", "¿es buena compra X?", wants a PEG ratio, a Lynch-style verdict, or to compare several stocks. Triggers: "analiza acción", "stock analysis", "Lynch", "ticker", "invertir en", "PEG", "vale la pena comprar".
---

# Stock Analysis (Peter Lynch + AI filter)

Evaluate whether a company is a worthwhile investment. Wraps two deterministic Python tools that fetch live Yahoo Finance data; the agent interprets the output and gives a verdict.

## Tools (in this skill folder)

- `lynch_analyzer.py <TICKER> [--broker neon|swissquote|finanzen_zero] [--json]` — full single-stock analysis.
- `compare_stocks.py <TICKER1> <TICKER2> ...` — analyze several and rank them.

Dependencies: `pip install yfinance pandas requests`. Output JSON is saved to `.tmp/<TICKER>_analysis.json` in the current directory.

## How to run

```bash
python ~/.claude/skills/stock-analysis/lynch_analyzer.py TSMC
python ~/.claude/skills/stock-analysis/lynch_analyzer.py JEN.BR --json
```

Use the Yahoo Finance ticker (e.g. `TSM` for TSMC, `JEN.BR` for Brussels). If no data comes back, the company may be delisted, too small, or the ticker is wrong — tell the user, don't fabricate numbers.

## The 5-phase method (how to read the output)

1. **Data** — price, P/E, market cap, EPS growth, sector, dividend, debt.
2. **Lynch category** — Fast-Grower (20%+), Stalwart (10-12%), Slow Grower, Turnaround, Asset Play. Sets realistic return expectations.
3. **Valuation (PEG / PEGY)** — `PEG = P/E ÷ growth`; PEGY adds dividend %.
   - `< 0.5` 🟢 muy infravalorada · `0.5-1.0` 🟢 infravalorada · `1.0-1.5` 🟡 justa · `1.5-2.0` 🟠 cara · `> 2.0` 🔴 sobrevalorada.
4. **13 qualitative ingredients** — boring name, moat, recurring product, insider buying, buybacks, low debt (D/E<0.5), high margin, etc. **≥ 7/13 positive → keep going.**
5. **AI tailwind + broker viability** — +2 if the company benefits from AI (cost savings / critical infra / vertical integration). Then check it's buyable on the user's Swiss broker; small-caps (<$1B) usually need finanzen.net Zero.

## Verdict

- **Score ≥ 5/10** → 📈 BUY (solid fundamentals)
- **2-4** → 🔍 INVESTIGATE (needs validation)
- **< 2** → ⚠️ PASS

## Rules

- **Never invent financial numbers.** Every figure comes from the tool / Yahoo Finance. If a metric is missing, say "N/A", don't guess.
- Flag PEG anomalies (e.g. PEG ~0.1 from a 500% growth spike) as likely data errors — cross-check before trusting.
- This is analysis, not financial advice. State assumptions; the user decides and executes trades themselves.
- For foreign-dividend stocks on neon (1.5% FX drag), suggest an accumulating ETF alternative when relevant.
