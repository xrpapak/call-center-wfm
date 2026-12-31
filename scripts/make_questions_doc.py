"""Generate docs/QUESTIONS.md from the executed question manifest.

The catalogue is documentation only if it matches what actually ran, so this
script reads ``reports/questions/_manifest.csv`` instead of a hand-written list.
"""

from __future__ import annotations

import pandas as pd

from wfm.config import REPORTS, ROOT

HEADER = """# Business question catalogue

Total: **{count} questions**, all executed automatically by `pipeline.py` and
verified in CI. Every answer is written to `reports/questions/<ID>.csv`.

| ID | Question | Source file | Rows |
|---|---|---|---|
"""

FOOTER = """
## Adding a new question

1. Add it to one of the `sql/questions/*.sql` files using the marker format:

```sql
-- @q: Q65 | Short English title
SELECT ... FROM stg_calls
```

2. Run `make pipeline`. The question executes, `reports/questions/Q65.csv` is
   written, and the entry is recorded in `_manifest.csv`.
3. If the SQL breaks, CI fails — the catalogue cannot rot silently.

## Questions these data cannot answer

Being explicit about limits is part of the analysis. The dataset is **a single
file with 1,251 daily rows** and nine columns. It contains no:

| Missing | What it would answer | What this project does instead |
|---|---|---|
| Timestamps (date, time of day) | Seasonality, day of week, holidays | Axis is a sequential day index; weekly periodicity is tested with ACF and stated as an assumption |
| 15/30-minute intervals | Real intraday staffing and adherence | Daily Erlang C with an explicit 8-hour operating assumption |
| Agent headcount per day | True occupancy and shrinkage | `implied_agents` is **inferred** from observed SLA via inverse Erlang C and labelled as an estimate |
| After-call work (ACW) | True handle time | Talk time is used as a proxy — which is why Erlang C is optimistic by about 15 pp |
| Abandonment reasons, queue, IVR | Root-cause diagnosis | Correlations only, never causation |
| Cost per call, contracts | True cost | Parameterised cost model in `wfm/config.py` |

This is the correct conclusion for a daily-aggregate dataset: it supports
reliable **relative** conclusions (which day is worse, how much one extra agent
buys) rather than absolute capacity predictions.
"""


def main() -> None:
    manifest = pd.read_csv(REPORTS / "questions" / "_manifest.csv")
    lines = [HEADER.format(count=len(manifest))]
    for row in manifest.itertuples():
        lines.append(f"| {row.id} | {row.title} | `{row.source}` | {row.rows} |")
    lines.append(FOOTER)
    target = ROOT / "docs" / "QUESTIONS.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"{target.relative_to(ROOT)}: {len(manifest)} questions")


if __name__ == "__main__":
    main()
