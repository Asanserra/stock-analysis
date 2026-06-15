# stock-analysis

A Claude Code skill that analyzes a stock as an investment using **Peter Lynch's methodology** — category, PEG/PEGY valuation, the 13 qualitative ingredients — plus an AI-tailwind filter and Swiss-broker viability (neon, Swissquote, finanzen.net Zero). Pulls live data from Yahoo Finance.

## Usage

```bash
pip install yfinance pandas requests

python lynch_analyzer.py TSMC            # single stock
python lynch_analyzer.py JEN.BR --json   # JSON output
python compare_stocks.py MELI SE CPNG    # compare and rank
```

Use the Yahoo Finance ticker (e.g. `TSM` for TSMC). Output JSON is saved to `.tmp/<TICKER>_analysis.json` in the current directory.

## Method

1. **Data** — price, P/E, market cap, EPS growth, sector, dividend, debt
2. **Lynch category** — Fast-Grower / Stalwart / Slow Grower / Turnaround / Asset Play
3. **Valuation** — `PEG = P/E ÷ growth`; PEGY adds dividend %
4. **13 qualitative ingredients** — ≥ 7/13 positive to proceed
5. **AI tailwind + broker viability** — buyability on Swiss brokers

**Verdict:** score ≥ 5/10 → BUY · 2-4 → INVESTIGATE · < 2 → PASS

## Notes

Analysis, not financial advice. All figures come from Yahoo Finance — never fabricated. The user decides and executes trades themselves.
