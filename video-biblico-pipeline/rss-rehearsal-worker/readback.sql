-- One data-only query; no writes. Export the receipt_json cell privately.
SELECT json_object(
    'schema_version', 1,
    'reservations', json((SELECT json_group_array(json_object(
        'run_id', run_id, 'scheduled_at', scheduled_at
    )) FROM synthetic_schedule_reservations)),
    'captures', json((SELECT json_group_array(json_object(
        'run_id', run_id, 'country', country, 'collected_at_utc', collected_at_utc,
        'request_sha256', request_sha256, 'payload_sha256', payload_sha256,
        'bytes', bytes, 'payload_hex', hex(payload)
    )) FROM synthetic_schedule_captures)),
    'outcomes', json((SELECT json_group_array(json_object(
        'run_id', run_id, 'status', status, 'manifest_sha256', manifest_sha256
    )) FROM synthetic_schedule_outcomes))
) AS receipt_json;
