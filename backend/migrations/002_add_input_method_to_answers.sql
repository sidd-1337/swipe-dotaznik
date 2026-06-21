-- Add input_method column to answers (swipe | button | NULL).
-- Existing rows remain NULL, because historical data cannot be reliably classified
-- (button entries used hardcoded swipe_distance=0.7, swipe_velocity=0.5,
-- so a heuristic match would be brittle). Analytics that depend on
-- input_method should filter NULL rows out (e.g. _swipe_behavior).
-- Run once against each DB (dev, Railway prod).
-- Requires PostgreSQL 9.1+ for ENUM type; downgrade is below.

DO $$ BEGIN
    CREATE TYPE input_method_enum AS ENUM ('swipe', 'button');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

ALTER TABLE answers
    ADD COLUMN IF NOT EXISTS input_method input_method_enum NULL;

-- Downgrade (manual):
--   ALTER TABLE answers DROP COLUMN input_method;
--   DROP TYPE input_method_enum;
