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


def test_embedding_retry_waits_as_long_as_gemini_asks():
    from app.integrations.gemini_embeddings import MAX_WAIT_SECONDS, _retry_after

    assert _retry_after(RuntimeError("429 RESOURCE_EXHAUSTED ... Please retry in 6.37s.")) == 7.37
    assert _retry_after(RuntimeError("429 with no hint")) == 30
    assert _retry_after(RuntimeError("retry in 500s")) == MAX_WAIT_SECONDS


def test_embedding_budget_waits_when_the_minute_is_full(monkeypatch):
    import app.integrations.gemini_embeddings as emb

    clock = {"now": 1000.0}
    slept = []
    monkeypatch.setattr(emb.time, "monotonic", lambda: clock["now"])

    def fake_sleep(seconds):
        slept.append(seconds)
        clock["now"] += seconds

    monkeypatch.setattr(emb.time, "sleep", fake_sleep)
    budget = emb._MinuteBudget(90)
    budget.take(50)
    budget.take(40)  # exactly 90: no wait
    assert slept == []
    budget.take(50)  # over the limit: waits for the first batch to age out
    assert slept and 60 <= sum(slept) <= 61
