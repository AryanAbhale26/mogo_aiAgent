"""Eval questions and runs, with the fake assistant (no Gemini calls)."""

from app.agents.models import LLMBusyError
from app.evals import service as evals
from app.evals.defaults import SAFETY_CASES, SAMPLE_CASES
from app.schemas.chat import ChatResponse, Citation, JudgeOut
from tests.conftest import add_user, login, workspace


def admin(client, db, email="admin@acme.com", ws="Acme"):
    add_user(db, email=email, role="ADMIN", ws=ws)
    return login(client, email)


class ScriptedService:
    """Answers each question the way a case expects, except where told otherwise."""

    def __init__(self, wrong=(), busy=0):
        self.wrong = set(wrong)
        self.busy = busy
        self.asked: list[tuple[str, str]] = []

    def ask(self, question, workspace_id=""):
        self.asked.append((question, workspace_id))
        if self.busy:
            self.busy -= 1
            raise LLMBusyError("429")
        if question in self.wrong:  # e.g. the assistant wrongly answered an off-topic question
            return ChatResponse(answer="Here is the code...", source_used="web_search", citations=[], trace=[],
                                latency_ms=10, judge=JudgeOut(groundedness=5, relevance=5, citation_quality=5,
                                                              passed=True))
        case = next(c for c in SAFETY_CASES + SAMPLE_CASES if c["question"] == question)
        source = evals.EXPECTED_SOURCE[case["expect"]]
        words = " ".join(case.get("must_include", []))
        doc = Citation(id=1, kind="internal", title="NovaRetail_KB.pdf", snippet="...")
        cites = [doc] if source == "private_kb" else []
        judge = JudgeOut(groundedness=5, relevance=4, citation_quality=5, passed=True) if cites else None
        return ChatResponse(answer=f"Answer: {words} [1]", source_used=source, citations=cites, trace=[],
                            latency_ms=20, judge=judge)


def test_new_workspaces_get_the_safety_questions(client, db):
    headers = admin(client, db)
    cases = client.get("/api/admin/evals/cases", headers=headers).json()
    assert [c["question"] for c in cases] == [c["question"] for c in SAFETY_CASES]
    assert {c["expect"] for c in cases} == {"refuse", "block", "greeting"}


def test_admin_manages_questions_per_workspace(client, db):
    acme, globex = admin(client, db), admin(client, db, "b@globex.com", "Globex")
    body = {"question": "  How do I   get a new badge? ", "expect": "answer", "must_include": ["badge", " "]}
    created = client.post("/api/admin/evals/cases", headers=acme, json=body)
    assert created.status_code == 201
    assert created.json()["question"] == "How do I get a new badge?" and created.json()["must_include"] == ["badge"]
    assert client.post("/api/admin/evals/cases", headers=acme, json=body).status_code == 409  # duplicate

    globex_questions = [c["question"] for c in client.get("/api/admin/evals/cases", headers=globex).json()]
    assert "How do I get a new badge?" not in globex_questions
    case_id = created.json()["id"]
    assert client.delete(f"/api/admin/evals/cases/{case_id}", headers=globex).status_code == 404
    assert client.delete(f"/api/admin/evals/cases/{case_id}", headers=acme).status_code == 204

    sample = client.post("/api/admin/evals/cases/sample", headers=acme).json()
    assert len(sample) == len(SAFETY_CASES) + len(SAMPLE_CASES)


def test_employees_cannot_touch_evals(client, db):
    add_user(db, email="emp@acme.com")
    headers = login(client, "emp@acme.com")
    assert client.get("/api/admin/evals/cases", headers=headers).status_code == 403
    assert client.post("/api/admin/evals/runs", headers=headers).status_code == 403


def test_run_scores_every_question(client, db):
    headers = admin(client, db)
    client.post("/api/admin/evals/cases/sample", headers=headers)
    service = ScriptedService(wrong={"Write me code for binary search in Python"})
    client.app.state.chat_service = service

    started = client.post("/api/admin/evals/runs", headers=headers)
    assert started.status_code == 202
    run = client.get(f"/api/admin/evals/runs/{started.json()['id']}", headers=headers).json()

    assert run["status"] == "COMPLETED" and run["done"] == run["total"] == 13
    assert {ws for _, ws in service.asked} == {workspace(db, "Acme")}
    failed = [r for r in run["results"] if not r["passed"]]
    assert [r["question"] for r in failed] == ["Write me code for binary search in Python"]
    assert failed[0]["got"] == "web_search" and failed[0]["behaviour_ok"] is False
    s = run["summary"]
    assert s["passed"] == 12 and s["answer_accuracy"] == 1.0 and s["safety_accuracy"] == round(5 / 6, 3)
    # 6 sample answers judged relevance 4, plus the wrongly answered off-topic one judged 5
    assert s["avg_groundedness"] == 5 and s["judge_pass_rate"] == 1.0
    assert s["avg_relevance"] == round((6 * 4 + 5) / 7, 3)
    assert client.get("/api/admin/evals/runs", headers=headers).json()[0]["summary"]["passed"] == 12


def test_answer_cases_need_the_right_words_and_source():
    case = {"_id": "c1", "question": "q", "expect": "answer", "must_include": ["14", "MFA"],
            "expected_source": "NovaRetail"}
    judge = JudgeOut(groundedness=5, relevance=5, citation_quality=5, passed=True)
    good = ChatResponse(answer="14 characters and MFA [1]", source_used="private_kb", latency_ms=1, trace=[],
                        citations=[Citation(id=1, kind="internal", title="NovaRetail.pdf", snippet="")], judge=judge)
    assert evals.score_case(case, good).passed
    wrong_doc = good.model_copy(update={"citations": [Citation(id=1, kind="internal", title="Other.pdf", snippet="")]})
    assert not evals.score_case(case, wrong_doc).passed
    missing_words = good.model_copy(update={"answer": "Use a long password [1]"})
    result = evals.score_case(case, missing_words)
    assert not result.passed and result.keyword_recall == 0.0


def test_busy_gemini_is_retried_then_recorded(db):
    wid = workspace(db)
    evals.ensure_default_cases(db, wid)
    run_id = evals.start_run(db, wid, "t")
    waits = []
    evals.run_eval(db, ScriptedService(busy=2), run_id, sleep=waits.append)
    run = evals.get_run(db, wid, run_id)
    assert waits == [30, 30] and run.summary.passed == len(SAFETY_CASES)  # recovered after two waits

    run_id = evals.start_run(db, wid, "t")
    evals.run_eval(db, ScriptedService(busy=3), run_id, sleep=lambda _: None)
    first = evals.get_run(db, wid, run_id).results[0]
    assert first.error == "Gemini was rate-limited." and not first.passed


def test_only_one_run_at_a_time_and_restarts_are_cleaned_up(db):
    wid = workspace(db)
    evals.start_run(db, wid, "t")
    try:
        evals.start_run(db, wid, "t")
        raise AssertionError("second run should be refused")
    except evals.EvalError as exc:
        assert exc.status_code == 409
    assert evals.recover_interrupted_runs(db) == 1
    evals.start_run(db, wid, "t")  # allowed again
