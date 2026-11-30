-- ============================================================================
-- Migration 0021 — dMAT schedule for the 2027 sittings
--
-- 0020 seeded the single 2026 sitting (test 26 Sep 2026). That sitting is over,
-- and the automatic refresh (app/services/news_ingest.py) can no longer update
-- it: aps-india.de/dmat dropped the "Current schedule" list the scraper parses
-- and now lists two 2027 test sessions instead. So the rows are replaced here.
--
-- India dates, as published by g.a.s.t. on https://www.d-mat.de/en/dmat-in-india/
-- and APS India on https://aps-india.de/dmat (checked 30 Nov 2026):
--   registration opened 28 Oct 2026
--   January sitting: register by 4 Jan 2027, test 16 Jan 2027, results 8 Feb 2027
--   March sitting:   register by 1 Mar 2027, test 13 Mar 2027, results 5 Apr 2027
--
-- The "dMAT mandatory in APS" milestone (Summer 2027) is kept unchanged.
-- Re-runnable: deletes are by label and inserts use on conflict.
-- ============================================================================

delete from mock_db.exam_dates
where label in (
  'Registration opens',
  'Registration deadline',
  'dMAT test date',
  'Certificate available'
);

insert into mock_db.exam_dates (label, date, display) values
  ('Registration opens (2027 sittings)',     date '2026-10-28', '28 Oct 2026'),
  ('January sitting: registration deadline', date '2027-01-04', '4 Jan 2027'),
  ('January sitting: test date',             date '2027-01-16', '16 Jan 2027'),
  ('January sitting: results',               date '2027-02-08', '8 Feb 2027'),
  ('March sitting: registration deadline',   date '2027-03-01', '1 Mar 2027'),
  ('March sitting: test date',               date '2027-03-13', '13 Mar 2027'),
  ('March sitting: results',                 date '2027-04-05', '5 Apr 2027')
on conflict (label) do update
  set date = excluded.date, display = excluded.display, updated_at = now();
