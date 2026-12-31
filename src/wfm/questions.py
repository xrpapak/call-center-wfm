"""Execute the business-question catalogue and persist every answer.

Each ``sql/questions/*.sql`` file holds queries separated by a marker line::

    -- @q: Q01 | Mean service level with a confidence interval

The runner executes all of them against DuckDB, writes one CSV per question and
returns a manifest, so the catalogue is proven to run rather than just claimed.
"""

from __future__ import annotations

import re
from pathlib import Path

import duckdb
import pandas as pd

from wfm.config import REPORTS, SQL_DIR

MARKER = re.compile(r"^--\s*@q:\s*(?P<id>[A-Z]\d+)\s*\|\s*(?P<title>.+?)\s*$", re.MULTILINE)


def parse_catalogue(sql_dir: Path = SQL_DIR / "questions") -> list[dict[str, str]]:
    """Split every question file into ``{id, title, sql, source}`` records."""
    questions: list[dict[str, str]] = []
    for path in sorted(sql_dir.glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        matches = list(MARKER.finditer(text))
        for position, match in enumerate(matches):
            end = matches[position + 1].start() if position + 1 < len(matches) else len(text)
            body = text[match.end():end].strip()
            body = body.split("-- @end")[0].strip().rstrip(";").strip()
            if body:
                questions.append({
                    "id": match.group("id"),
                    "title": match.group("title"),
                    "sql": body,
                    "source": path.name,
                })
    return questions


def run_catalogue(connection: duckdb.DuckDBPyConnection,
                  output_dir: Path = REPORTS / "questions") -> pd.DataFrame:
    """Execute every catalogued question and write ``<id>.csv`` per answer."""
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for question in parse_catalogue():
        try:
            result = connection.execute(question["sql"]).df()
            result.to_csv(output_dir / f"{question['id']}.csv", index=False)
            rows.append({
                "id": question["id"], "title": question["title"],
                "source": question["source"], "rows": len(result),
                "columns": ", ".join(map(str, result.columns)), "status": "ok",
                "error": "",
            })
        except Exception as exc:  # noqa: BLE001 - surfaced in the manifest
            rows.append({
                "id": question["id"], "title": question["title"],
                "source": question["source"], "rows": 0, "columns": "",
                "status": "failed", "error": str(exc).splitlines()[0][:200],
            })
    manifest = pd.DataFrame(rows)
    manifest.to_csv(output_dir / "_manifest.csv", index=False)
    return manifest
