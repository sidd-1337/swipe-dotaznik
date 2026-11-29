-- Per-questionnaire precision stopping threshold of the adaptive test plus
-- optional short aliases for questions and respondent form fields.
--   questionnaires.se_stop_threshold: adaptive test stops (after at least
--     cat_min_items answers) when SE(theta) < se_stop_threshold. DEFAULT 0.32
--     (~ reliability 0.90) keeps the previous global behaviour for existing
--     rows; NULL = precision criterion off (classification and max_questions
--     still apply).
--   questions.alias / respondent_form_fields.alias: optional short identifier
--     (max 32 chars) used for exports and analyses; NULL = not set.
-- Run once against each DB (dev, prod).
--
-- PostgreSQL syntax (ADD COLUMN IF NOT EXISTS).

ALTER TABLE questionnaires
    ADD COLUMN IF NOT EXISTS se_stop_threshold DOUBLE PRECISION DEFAULT 0.32;

ALTER TABLE questions
    ADD COLUMN IF NOT EXISTS alias VARCHAR(32);

ALTER TABLE respondent_form_fields
    ADD COLUMN IF NOT EXISTS alias VARCHAR(32);

-- Downgrade (manual):
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS se_stop_threshold;
--   ALTER TABLE questions DROP COLUMN IF EXISTS alias;
--   ALTER TABLE respondent_form_fields DROP COLUMN IF EXISTS alias;
