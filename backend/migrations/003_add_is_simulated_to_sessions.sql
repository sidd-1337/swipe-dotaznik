-- Add is_simulated flag to respondent_sessions for marking deterministic
-- test populations. Real respondents stay False (default); the seed script
-- sets True so cleanup can target only simulated rows and analytics can
-- exclude them from reports of real respondent data.

ALTER TABLE respondent_sessions
    ADD COLUMN IF NOT EXISTS is_simulated BOOLEAN NOT NULL DEFAULT FALSE;

CREATE INDEX IF NOT EXISTS idx_sessions_is_simulated
    ON respondent_sessions(is_simulated);

-- Downgrade (manual):
--   DROP INDEX IF EXISTS idx_sessions_is_simulated;
--   ALTER TABLE respondent_sessions DROP COLUMN IF EXISTS is_simulated;
