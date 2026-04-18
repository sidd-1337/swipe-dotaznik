-- Rename response_enum value 'unknown' -> 'dk'
-- Run once against each DB (dev, Railway prod).
-- Requires PostgreSQL 10+ (ALTER TYPE ... RENAME VALUE).

ALTER TYPE response_enum RENAME VALUE 'unknown' TO 'dk';
