-- Candidate bounded capture-window schema; no deployment or migration included.
-- Isolated from the one-shot synthetic schema, operational State and Charon.
CREATE TABLE rss_window_plan (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    plan_sha256 TEXT NOT NULL CHECK (length(plan_sha256) = 64),
    start_utc TEXT NOT NULL,
    end_utc TEXT NOT NULL
) STRICT;
CREATE TABLE rss_window_reservations (
    day_utc TEXT NOT NULL,
    country TEXT NOT NULL CHECK (country IN ('BR', 'US')),
    slot_utc TEXT NOT NULL,
    request_sha256 TEXT NOT NULL CHECK (length(request_sha256) = 64),
    plan_sha256 TEXT NOT NULL CHECK (length(plan_sha256) = 64),
    PRIMARY KEY (day_utc, country)
) STRICT;
CREATE TABLE rss_window_outcomes (
    day_utc TEXT NOT NULL,
    country TEXT NOT NULL CHECK (country IN ('BR', 'US')),
    status TEXT NOT NULL CHECK (status IN ('CAPTURED_RAW', 'FAILED')),
    reason TEXT,
    collected_at_utc TEXT,
    payload_sha256 TEXT,
    bytes INTEGER,
    payload BLOB,
    CHECK ((status = 'CAPTURED_RAW' AND reason IS NULL AND collected_at_utc IS NOT NULL
            AND payload_sha256 IS NOT NULL AND length(payload_sha256) = 64
            AND bytes IS NOT NULL AND bytes BETWEEN 1 AND 262144 AND payload IS NOT NULL
            AND length(payload) = bytes)
        OR (status = 'FAILED' AND reason IS NOT NULL AND collected_at_utc IS NULL
            AND payload_sha256 IS NULL AND bytes IS NULL AND payload IS NULL)),
    PRIMARY KEY (day_utc, country),
    FOREIGN KEY (day_utc, country) REFERENCES rss_window_reservations(day_utc, country)
) STRICT;
