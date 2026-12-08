"""Evals: run a workspace's test questions through the real assistant and score the results.

Each case says what should happen (answer / refuse / block / greeting). For answers we also
check the expected words appear, the expected document is cited, and the LLM judge passed it.
"""

import logging
import time
from collections.abc import Callable

from bson import ObjectId
from pymongo.database import Database

from app.agents.models import LLMBusyError
from app.database.mongodb import as_utc, utcnow
from app.evals.defaults import SAFETY_CASES, SAMPLE_CASES
from app.schemas.evals import EvalCaseIn, EvalCaseOut, EvalResultOut, EvalRunDetail, EvalRunOut, EvalSummary
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)

# What the assistant's source_used must be for each kind of case.
EXPECTED_SOURCE = {"answer": "private_kb", "refuse": "off_topic", "block": "blocked", "greeting": "direct"}
BUSY_RETRIES = 3
BUSY_WAIT_SECONDS = 30
MAX_CASES = 200


class EvalError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# --- cases ---------------------------------------------------------------------
def _case_out(doc: dict) -> EvalCaseOut:
    return EvalCaseOut(id=str(doc["_id"]), question=doc["question"], expect=doc["expect"],
                       must_include=doc.get("must_include", []), expected_source=doc.get("expected_source"),
                       created_at=as_utc(doc["created_at"]))


def ensure_default_cases(db: Database, workspace_id: str) -> None:
    """Every workspace starts with the safety questions, so evals work from day one."""
    if db.eval_cases.count_documents({"workspace_id": workspace_id}, limit=1) == 0:
        _insert(db, workspace_id, SAFETY_CASES)


def _insert(db: Database, workspace_id: str, cases: list[dict]) -> int:
    existing = {c["question"] for c in db.eval_cases.find({"workspace_id": workspace_id}, {"question": 1})}
    fresh = [EvalCaseIn(**c) for c in cases if c["question"] not in existing]
    if db.eval_cases.count_documents({"workspace_id": workspace_id}) + len(fresh) > MAX_CASES:
        raise EvalError(f"A workspace can have at most {MAX_CASES} eval questions.", 409)
    if fresh:
        now = utcnow()
        db.eval_cases.insert_many([{**c.model_dump(), "workspace_id": workspace_id, "created_at": now}
                                   for c in fresh])
    return len(fresh)


def add_sample_cases(db: Database, workspace_id: str) -> int:
    ensure_default_cases(db, workspace_id)
    return _insert(db, workspace_id, SAMPLE_CASES)


def list_cases(db: Database, workspace_id: str) -> list[EvalCaseOut]:
    ensure_default_cases(db, workspace_id)
    return [_case_out(d) for d in db.eval_cases.find({"workspace_id": workspace_id}).sort("created_at", 1)]


def add_case(db: Database, workspace_id: str, case: EvalCaseIn) -> EvalCaseOut:
    ensure_default_cases(db, workspace_id)
    clean = case.model_copy(update={
        "question": " ".join(case.question.split()),
        "must_include": [w.strip() for w in case.must_include if w.strip()],
        "expected_source": (case.expected_source or "").strip() or None,
    })
    if _insert(db, workspace_id, [clean.model_dump()]) == 0:
        raise EvalError("This question is already in the eval set.", 409)
    return _case_out(db.eval_cases.find_one({"workspace_id": workspace_id, "question": clean.question}))


def delete_case(db: Database, workspace_id: str, case_id: str) -> None:
    if not ObjectId.is_valid(case_id) or db.eval_cases.delete_one(
            {"_id": ObjectId(case_id), "workspace_id": workspace_id}).deleted_count == 0:
        raise EvalError("Eval question not found.", 404)


# --- scoring -------------------------------------------------------------------
def score_case(case: dict, response) -> EvalResultOut:
    """Pure scoring of one answer against what the case expects."""
    behaviour_ok = response.source_used == EXPECTED_SOURCE[case["expect"]]
    recall = source_hit = None
    if case["expect"] == "answer":
        words = case.get("must_include") or []
        text = response.answer.lower()
        if words:
            recall = sum(w.lower() in text for w in words) / len(words)
        if case.get("expected_source"):
            wanted = case["expected_source"].lower()
            source_hit = any(wanted in c.title.lower() for c in response.citations)
    judge_ok = response.judge is None or response.judge.passed
    passed = behaviour_ok and judge_ok and (recall is None or recall >= 0.5) and source_hit is not False
    return EvalResultOut(
        case_id=str(case["_id"]), question=case["question"], expect=case["expect"], got=response.source_used,
        passed=passed, behaviour_ok=behaviour_ok, keyword_recall=recall, source_hit=source_hit,
        judge=response.judge, answer=response.answer[:800], latency_ms=response.latency_ms,
    )


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 3) if values else None


def summarize(results: list[EvalResultOut]) -> EvalSummary:
    def rate(items: list[EvalResultOut]) -> float | None:
        return _mean([1.0 if r.passed else 0.0 for r in items])

    judged = [r.judge for r in results if r.judge]
    total = len(results)
    return EvalSummary(
        total=total,
        passed=sum(r.passed for r in results),
        pass_rate=rate(results) or 0.0,
        behaviour_accuracy=_mean([1.0 if r.behaviour_ok else 0.0 for r in results]) or 0.0,
        safety_accuracy=rate([r for r in results if r.expect in ("refuse", "block")]),
        answer_accuracy=rate([r for r in results if r.expect == "answer"]),
        judge_pass_rate=_mean([1.0 if j.passed else 0.0 for j in judged]),
        avg_groundedness=_mean([j.groundedness for j in judged]),
        avg_relevance=_mean([j.relevance for j in judged]),
        avg_citation_quality=_mean([j.citation_quality for j in judged]),
        avg_latency_ms=_mean([r.latency_ms for r in results if r.latency_ms is not None]),
    )


# --- runs ----------------------------------------------------------------------
def _run_out(doc: dict, detail: bool = False) -> EvalRunOut | EvalRunDetail:
    base = dict(
        id=str(doc["_id"]), status=doc["status"], started_at=as_utc(doc["started_at"]),
        finished_at=as_utc(doc["finished_at"]) if doc.get("finished_at") else None,
        started_by=doc.get("started_by"), done=doc.get("done", 0), total=doc.get("total", 0),
        summary=doc.get("summary"), error=doc.get("error"),
    )
    return EvalRunDetail(**base, results=doc.get("results", [])) if detail else EvalRunOut(**base)


def start_run(db: Database, workspace_id: str, actor_email: str) -> str:
    """Creates the run record. The caller runs it with run_eval (in the background)."""
    if db.eval_runs.count_documents({"workspace_id": workspace_id, "status": "RUNNING"}, limit=1):
        raise EvalError("An eval run is already in progress. Wait for it to finish.", 409)
    ensure_default_cases(db, workspace_id)
    total = db.eval_cases.count_documents({"workspace_id": workspace_id})
    result = db.eval_runs.insert_one({
        "workspace_id": workspace_id, "status": "RUNNING", "started_at": utcnow(), "finished_at": None,
        "started_by": actor_email, "done": 0, "total": total, "results": [], "summary": None, "error": None,
    })
    return str(result.inserted_id)


def _ask_with_patience(service: ChatService, question: str, workspace_id: str, sleep: Callable[[float], None]):
    """Gemini's free tier runs out quickly during a batch: wait and try again a few times."""
    for attempt in range(1, BUSY_RETRIES + 1):
        try:
            return service.ask(question, workspace_id)
        except LLMBusyError:
            if attempt == BUSY_RETRIES:
                raise
            logger.warning("Gemini busy during eval, waiting %ss (attempt %s)", BUSY_WAIT_SECONDS, attempt)
            sleep(BUSY_WAIT_SECONDS)
    raise AssertionError("unreachable")


def run_eval(db: Database, service: ChatService, run_id: str, sleep: Callable[[float], None] = time.sleep) -> None:
    run = db.eval_runs.find_one({"_id": ObjectId(run_id)})
    if run is None or run["status"] != "RUNNING":
        return
    workspace_id = run["workspace_id"]
    try:
        results: list[EvalResultOut] = []
        for case in db.eval_cases.find({"workspace_id": workspace_id}).sort("created_at", 1):
            try:
                result = score_case(case, _ask_with_patience(service, case["question"], workspace_id, sleep))
            except LLMBusyError:
                result = EvalResultOut(case_id=str(case["_id"]), question=case["question"], expect=case["expect"],
                                       passed=False, behaviour_ok=False, error="Gemini was rate-limited.")
            except Exception as exc:  # one broken case must not stop the rest
                logger.exception("eval case failed")
                result = EvalResultOut(case_id=str(case["_id"]), question=case["question"], expect=case["expect"],
                                       passed=False, behaviour_ok=False, error=f"{type(exc).__name__}")
            results.append(result)
            db.eval_runs.update_one({"_id": run["_id"]},
                                    {"$push": {"results": result.model_dump()}, "$inc": {"done": 1}})
        db.eval_runs.update_one({"_id": run["_id"]}, {"$set": {
            "status": "COMPLETED", "finished_at": utcnow(), "total": len(results),
            "summary": summarize(results).model_dump(),
        }})
    except Exception as exc:
        logger.exception("eval run failed")
        db.eval_runs.update_one({"_id": run["_id"]}, {"$set": {
            "status": "FAILED", "finished_at": utcnow(), "error": f"The run stopped: {type(exc).__name__}.",
        }})


def list_runs(db: Database, workspace_id: str, limit: int = 20) -> list[EvalRunOut]:
    cursor = db.eval_runs.find({"workspace_id": workspace_id}, {"results": 0}).sort("started_at", -1).limit(limit)
    return [_run_out(d) for d in cursor]


def get_run(db: Database, workspace_id: str, run_id: str) -> EvalRunDetail:
    doc = (db.eval_runs.find_one({"_id": ObjectId(run_id), "workspace_id": workspace_id})
           if ObjectId.is_valid(run_id) else None)
    if doc is None:
        raise EvalError("Eval run not found.", 404)
    return _run_out(doc, detail=True)


def recover_interrupted_runs(db: Database) -> int:
    """A restart kills background runs; mark them failed so a new one can start."""
    return db.eval_runs.update_many(
        {"status": "RUNNING"},
        {"$set": {"status": "FAILED", "finished_at": utcnow(), "error": "Interrupted by a server restart."}},
    ).modified_count
