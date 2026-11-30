# Release notes: dMAT 2027 dates, Tourism field, house style, noindex

**Date:** 30 November 2026
**Branches:** `fix/dmat-2027-dates-and-fields` in both repos
- `mocks` (backend): commit `b60f626`
- `Mock_FE` (frontend): commit `a612ff4`

Both branches must be deployed together. The frontend sends the new field value
`tourism_hospitality`, which the old backend rejects.

## What changed

### 1. dMAT dates for 2027

The 26 September 2026 sitting is over. The 2027 India sittings, from
d-mat.de/en/dmat-in-india and aps-india.de/dmat (checked 30 Nov 2026):

| Sitting | Register by | Test | Results |
| --- | --- | --- | --- |
| January | 4 Jan 2027 | 16 Jan 2027 | 8 Feb 2027 |
| March | 1 Mar 2027 | 13 Mar 2027 | 5 Apr 2027 |

- **Sign-in page** (`Mock_FE/lib/exam-showcase.ts`): tagline and the sitting
  card now show these dates.
- **Dates screen**: new migration `migrations/0021_dmat_2027_schedule.sql`
  replaces the 2026 rows in `exam_dates`.
- **Why a migration:** the automatic refresh (`news_ingest.py`) reads a
  "Current schedule" list on aps-india.de/dmat. That list is gone (the page now
  lists two test sessions), so the refresh no longer updates dates. Until the
  scraper is rebuilt for two sittings a year, dates are updated by migration.

### 2. Who must take the dMAT

APS India added Tourism, Travel, Hotel and Hospitality on 5 Nov 2026, and an
exemption for applicants who passed both JEE Main and JEE Advanced on 26 Nov 2026.

- New field key `tourism_hospitality`: `dashboard._DMAT_FIELDS` (with programme
  keywords), `me._DMAT_FIELD_KEYS`, schemas, frontend `DmatField` and the
  college predictor's field picker.
- The admission note and the sign-in card name the new field and the JEE exemption.

### 3. House style: no em dashes or semicolons in student-facing text

- **Frontend:** every student-facing string. Comments and the lone "—" used as
  an empty-value mark (no rank, no time) are unchanged.
- **Backend messages:** admission note, readiness notes, recognition messages,
  pacing tip, submit and timeout messages.
- **`tidy_text()`** in `app/services/news_ingest.py`: "a — b" becomes "a, b"
  (titles "A: B") and "a; b" becomes "a. B". Pure and idempotent, with tests.
  - Applied to ingested news. The dedup key is still built from the scraped
    title, so rows stored before this change are not inserted again.
  - Applied to every AI insight reply (`ai_insights._tidy_strings`), and the
    two feedback prompts carry the rule. Codes and enums are not touched.
- **Curated news cards** (`scripts/seed_news.py`): cleaned. Three had old facts
  and were corrected: dMAT format (3.5 hours with a break, Core Module, then
  the General Academic Module of about 60 questions), who must take it, and
  the deadline card (now the 2027 deadlines). `LEGACY_TITLES` removes the old
  copies on the next run.
- **Demo seed scripts** (`seed_demo_all.py`, `seed_deep_insights.py`): cleaned.

### 4. The app stays out of Google

- `Mock_FE/app/layout.tsx`: `robots: { index: false, follow: true }` on every page.
- `Mock_FE/next.config.ts`: `X-Robots-Tag: noindex` header on every response.
- Deliberately no robots.txt block: a blocked page cannot be crawled, so Google
  would never see the noindex. Links back to www.admitverse.com stay followable.

## After deploy: steps on the live database

None of these have been run. Each writes to the production Supabase database.

1. **Migration 0021** (2027 dates on the dates screen). Apply it on Supabase
   like the earlier migrations.
2. **Re-seed the news cards:** `python scripts/seed_news.py`
3. **Clean text already stored:**
   - Dry run first (read-only, writes nothing): `python scripts/tidy_display_text.py`
   - Then: `python scripts/tidy_display_text.py --apply` (one transaction)
   - The 30 Nov dry run found 545 values: 242 mock test titles
     ("X — Full Mock" becomes "X: Full Mock"), 20 syllabus chapter names,
     2 exam names, 1 category, 2 topic names, news text, the 50 demo AI
     feedback rows, 3 dashboard insights, 2 study plans and 4 share snapshots.

## Checks

- **Search:** `curl -I https://mock.admitverse.com/` shows `X-Robots-Tag: noindex`,
  and the page source has `<meta name="robots" content="noindex, follow">`.
  Pages already in Google drop out on the next crawl; Search Console's Removals
  tool speeds it up if the mock site is added there.
- **Dates screen:** shows the January and March 2027 rows after step 1.
- **College predictor:** offers four fields, and saving Tourism / Travel / Hotel /
  Hospitality works.
- **Tests:** backend `pytest`: 33 passed (30 Nov 2026).

## Open items

- **Question bank not cleaned (deliberate):** about 750 question stems, 136
  options, about 3,900 solutions and 40 passages contain em dashes or
  semicolons. Many are Hindi, where ";" is normal, or maths and list notation,
  where changing it can change the meaning. Suggested: English dMAT solutions
  and passages first, every change reviewed by a person before writing.
- **Schedule scraper:** rebuild `parse_schedule` for the new aps-india.de
  layout and two sittings a year.
- **CRM form name** "AV — Mock Test Signup" (`app/services/crm.py`) still has
  an em dash. Rename only together with the CRM side, or leads may stop matching.
- **Python version:** `pyproject.toml` asks for Python 3.12+. The code runs and
  its tests pass on 3.11.
