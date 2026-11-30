"""One-off: apply the house style (no em dashes, no semicolons) to display text
already stored in the database.

New text is already clean at the source (news ingest, AI insight replies, the
curated news cards and demo seeds). This fixes what was stored before that.

Covers names, titles, news and AI feedback. It deliberately does NOT touch the
question bank (questions, options, solutions, passages): there a semicolon or a
dash can be part of maths, a list or Hindi punctuation, so those need a review
of their own.

DRY RUN by default: prints how many values would change, with samples, and
writes nothing. Add --apply to write, all in one transaction.

Run:  python scripts/tidy_display_text.py            # dry run
      python scripts/tidy_display_text.py --apply    # write
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os

import asyncpg

from app.services.news_ingest import tidy_text

TITLE = {"dash": ": ", "semicolon": ", "}   # names and titles: "A: B", "a, b"
PROSE = {"dash": ": ", "semicolon": ". "}   # sentences: "a: b", "a. B"

# (table, column, style, kind, where). kind "text" or "jsonb" (every string
# inside the JSON is tidied, keys and non-strings are left as they are).
TARGETS: list[tuple[str, str, dict, str, str]] = [
    ("mock_tests", "title", TITLE, "text", ""),
    ("mock_tests", "description", PROSE, "text", ""),
    ("catalog_exams", "name", TITLE, "text", ""),
    ("mock_categories", "description", PROSE, "text", ""),
    ("syllabus_chapters", "name", TITLE, "text", ""),
    ("bank_topics", "name", TITLE, "text", ""),
    ("news_items", "title", TITLE, "text", "relevant"),
    ("news_items", "summary", PROSE, "text", "relevant"),
    ("attempt_insights", "headline", PROSE, "text", ""),
    ("attempt_insights", "goal", PROSE, "text", ""),
    ("attempt_insights", "current_status", PROSE, "text", ""),
    ("attempt_insights", "gap_diagnosis", PROSE, "text", ""),
    ("attempt_insights", "calibration_note", PROSE, "text", ""),
    ("attempt_insights", "recommended_method", PROSE, "text", ""),
    ("attempt_insights", "pacing_note", PROSE, "text", ""),
    ("attempt_insights", "next_actions", PROSE, "jsonb", ""),
    ("student_insights", "summary", PROSE, "text", ""),
    ("student_insights", "persistent_strengths", PROSE, "jsonb", ""),
    ("student_insights", "persistent_gaps", PROSE, "jsonb", ""),
    ("student_insights", "study_plan", PROSE, "jsonb", ""),
    ("ai_dashboard_insights", "payload", PROSE, "jsonb", ""),
    ("share_links", "payload", PROSE, "jsonb", ""),
]


def _tidy_json(value, style: dict):
    if isinstance(value, str):
        return tidy_text(value, **style)
    if isinstance(value, list):
        return [_tidy_json(v, style) for v in value]
    if isinstance(value, dict):
        return {k: _tidy_json(v, style) for k, v in value.items()}
    return value


async def run(apply: bool) -> None:
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise SystemExit("DATABASE_URL not set")
    settings = {"search_path": "mock_db,public"}
    if not apply:
        settings["default_transaction_read_only"] = "on"   # a dry run cannot write
    conn = await asyncpg.connect(dsn, statement_cache_size=0, server_settings=settings)
    total = 0
    try:
        async with conn.transaction():
            for table, col, style, kind, where in TARGETS:
                cond = f'"{col}"::text ~ \'—|;\\s\''
                if where:
                    cond += f" and {where}"
                rows = await conn.fetch(f'select id, "{col}" as v from "{table}" where {cond}')
                changes = []
                for r in rows:
                    if kind == "jsonb":
                        old = json.loads(r["v"]) if isinstance(r["v"], str) else r["v"]
                        new = _tidy_json(old, style)
                        if new != old:
                            changes.append((r["id"], json.dumps(new, ensure_ascii=False), old, new))
                    else:
                        new = tidy_text(r["v"], **style)
                        if new != r["v"]:
                            changes.append((r["id"], new, r["v"], new))
                total += len(changes)
                print(f"{table}.{col}: {len(changes)} to change")
                for _id, _store, old, new in changes[:3]:
                    print(f"   - {str(old)[:110]}")
                    print(f"   + {str(new)[:110]}")
                if apply and changes:
                    cast = "::jsonb" if kind == "jsonb" else ""
                    await conn.executemany(
                        f'update "{table}" set "{col}" = $2{cast} where id = $1',
                        [(c[0], c[1]) for c in changes],
                    )
            if not apply:
                raise _DryRun()
    except _DryRun:
        print(f"\nDRY RUN: {total} values would change. Nothing written. Re-run with --apply.")
    else:
        print(f"\nAPPLIED: {total} values changed.")
    finally:
        await conn.close()


class _DryRun(Exception):
    """Raised to roll back the transaction on a dry run."""


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:  # DATABASE_URL can also come from the environment
        pass
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true", help="write the changes (default: dry run)")
    asyncio.run(run(p.parse_args().apply))
