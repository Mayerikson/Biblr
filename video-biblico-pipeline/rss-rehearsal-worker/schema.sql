-- Isolated synthetic rehearsal only. Never apply to operational State/Charon.
CREATE TABLE synthetic_schedule_reservations (
    run_id TEXT PRIMARY KEY CHECK (run_id = 'rss-synthetic-schedule-v1'),
    scheduled_at TEXT NOT NULL
) STRICT;

CREATE TABLE synthetic_schedule_captures (
    run_id TEXT NOT NULL REFERENCES synthetic_schedule_reservations(run_id),
    country TEXT NOT NULL CHECK (country IN ('BR', 'US')),
    collected_at_utc TEXT NOT NULL,
    request_sha256 TEXT NOT NULL CHECK (length(request_sha256) = 64),
    payload_sha256 TEXT NOT NULL CHECK (length(payload_sha256) = 64),
    bytes INTEGER NOT NULL CHECK (bytes BETWEEN 1 AND 262144),
    payload BLOB NOT NULL CHECK (length(payload) = bytes),
    PRIMARY KEY (run_id, country)
) STRICT;

CREATE TABLE synthetic_schedule_outcomes (
    run_id TEXT PRIMARY KEY REFERENCES synthetic_schedule_reservations(run_id),
    status TEXT NOT NULL CHECK (status = 'SYNTHETIC_COMPLETE'),
    manifest_sha256 TEXT NOT NULL CHECK (length(manifest_sha256) = 64)
) STRICT;
