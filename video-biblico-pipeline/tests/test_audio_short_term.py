from vbp.audio_short_term import parse_short_term


def test_short_term():
    rows = "\n".join(
        f"t: {t} TARGET:-23 LUFS M: -20.0 S: {s} I: -20.0 LUFS"
        for t, s in [(2.9, -120), (3.1, -20), (3.2, -21), (4.1, -22), (5.1, -120)]
    )
    result = parse_short_term(rows)
    assert result["status"] == "MEASURED"
    assert [p["lufs"] for p in result["points"]] == [-20, -22, None]


def test_empty():
    assert parse_short_term("")["status"] == "REVIEW"
