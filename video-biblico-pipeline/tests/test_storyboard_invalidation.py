from vbp.pipeline import STORYBOARD_RULES_VERSION
from vbp.state import sha256_text


def test_storyboard_rules_version_invalidates_previously_cached_artifacts():
    previous_hash = sha256_text("same roteiro", "2", "same config", "same prompt")
    current_hash = sha256_text(
        "same roteiro",
        STORYBOARD_RULES_VERSION,
        "same config",
        "same prompt",
    )

    assert STORYBOARD_RULES_VERSION == "4"
    assert current_hash != previous_hash
