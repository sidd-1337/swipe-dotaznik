-- Per-questionnaire scoring of the respondent "don't know" (DK) answer.
--   'credit'  = DK contributes score_unknown to the content score (default,
--               keeps existing behaviour and all existing analytics).
--   'missing' = DK is treated as not answered: excluded from the base score,
--               Cronbach's alpha and point-biserial; respondents whose DK
--               share exceeds 50 % are dropped from reliability/descriptive.
-- Independent of allow_dk (whether the DK option is offered at all).
-- Run once against each DB (dev, Railway prod).
--
-- Postgres (dev/prod) uses VARCHAR below; on SQLite the same statement works.

ALTER TABLE questionnaires
    ADD COLUMN IF NOT EXISTS dk_scoring VARCHAR(10) NOT NULL DEFAULT 'credit';

-- Downgrade (manual):
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS dk_scoring;
