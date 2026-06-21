-- Per-questionnaire toggle for the respondent "don't know" (DK / swipe-up)
-- answer. Default TRUE keeps existing behaviour; instruments with a fixed
-- yes/no form (e.g. CES-D dichotomous) can switch it off so respondents see
-- only yes/no. Does not change scoring; when off, no DK answers are created.
-- Run once against each DB (dev, Railway prod).
--
-- Postgres (dev/prod) uses BOOLEAN below. On SQLite, BOOLEAN maps to the
-- generic SQLAlchemy boolean (stored as 0/1); the same statement works.

ALTER TABLE questionnaires
    ADD COLUMN IF NOT EXISTS allow_dk BOOLEAN NOT NULL DEFAULT TRUE;

-- Downgrade (manual):
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS allow_dk;
