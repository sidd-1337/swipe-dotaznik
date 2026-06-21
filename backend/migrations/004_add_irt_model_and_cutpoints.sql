-- Explicit IRT model per item + optional cut-point classification on the
-- questionnaire. The engine stays model-agnostic (it always uses the stored
-- a/b/c); irt_model only records the chosen model so the editor can show/lock
-- the relevant parameters. cut_points/category_labels/ci_multiplier drive the
-- optional screening stop-rule (terminate once theta ± ci_multiplier*SE no
-- longer crosses any cut-point). Run once against each DB (dev, Railway prod).
--
-- Postgres (dev/prod) uses JSONB below. On SQLite, replace JSONB with TEXT
-- (SQLAlchemy's generic JSON serialises lists to a TEXT JSON string there).

ALTER TABLE questions
    ADD COLUMN IF NOT EXISTS irt_model VARCHAR(3) NOT NULL DEFAULT '2PL';

-- Items with a guessing parameter are 3PL; the rest stay 2PL (the default).
UPDATE questions SET irt_model = '3PL' WHERE irt_guessing > 0;

ALTER TABLE questionnaires
    ADD COLUMN IF NOT EXISTS cut_points JSONB,
    ADD COLUMN IF NOT EXISTS category_labels JSONB,
    ADD COLUMN IF NOT EXISTS ci_multiplier DOUBLE PRECISION NOT NULL DEFAULT 1.65;

-- Downgrade (manual):
--   ALTER TABLE questions DROP COLUMN IF EXISTS irt_model;
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS cut_points;
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS category_labels;
--   ALTER TABLE questionnaires DROP COLUMN IF EXISTS ci_multiplier;
