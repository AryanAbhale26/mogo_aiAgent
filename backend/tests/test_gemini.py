import pytest

from app.integrations.gemini import _is_busy


@pytest.mark.parametrize("message", [
    "429 RESOURCE_EXHAUSTED. quota exceeded",
    "503 UNAVAILABLE. This model is currently experiencing high demand.",
])
def test_busy_errors_are_recognised(message):
    assert _is_busy(RuntimeError(message))


def test_other_errors_are_not_busy():
    assert not _is_busy(ValueError("400 INVALID_ARGUMENT"))
