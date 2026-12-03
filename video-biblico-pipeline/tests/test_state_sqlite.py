from vbp.state import State


def test_foreign_keys_enabled_on_every_connection(tmp_path):
    state = State(tmp_path / "research.sqlite3")

    with state.conn() as conn:
        assert conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] == 1

    with state.conn() as conn:
        assert conn.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] == 1


def test_existing_state_tables_are_preserved(tmp_path):
    state = State(tmp_path / "research.sqlite3")

    with state.conn() as conn:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

    assert {
        "episodes",
        "events",
        "artifacts",
        "approvals",
        "llm_cache",
        "kv",
    }.issubset(tables)