"""Run a workspace's eval questions against the real assistant (uses Gemini, Pinecone and Tavily).

Run from backend/:
    .venv\Scripts\python.exe -m app.scripts.run_evals --workspace mogo
    .venv\Scripts\python.exe -m app.scripts.run_evals --workspace mogo --add-sample-cases

Exit code 1 if fewer than --min-pass-rate of the questions pass, so it can gate a CI job later.
"""

import argparse
import sys

from app.core.config import get_settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect
from app.evals import service as evals
from app.main import create_chat_service, create_knowledge_base


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", required=True, help="workspace slug, e.g. mogo")
    parser.add_argument("--add-sample-cases", action="store_true", help="add the sample IT-handbook questions")
    parser.add_argument("--min-pass-rate", type=float, default=0.8)
    args = parser.parse_args()

    settings = get_settings()
    client, db = connect(settings)
    try:
        ensure_indexes(db)
        ws = db.workspaces.find_one({"slug": args.workspace})
        if ws is None:
            print(f"No workspace with slug '{args.workspace}'.")
            return 1
        wid = str(ws["_id"])
        if args.add_sample_cases:
            print(f"Added {evals.add_sample_cases(db, wid)} sample question(s).")
        service = create_chat_service(settings, create_knowledge_base(settings), db)
        run_id = evals.start_run(db, wid, "cli:run_evals")
        print(f"Running {evals.get_run(db, wid, run_id).total} question(s) for '{ws['name']}'. "
              "Gemini's free tier is slow; this can take a few minutes.")
        evals.run_eval(db, service, run_id)
        run = evals.get_run(db, wid, run_id)

        for r in run.results:
            mark = "PASS" if r.passed else "FAIL"
            judge = f" judge {r.judge.groundedness}/{r.judge.relevance}/{r.judge.citation_quality}" if r.judge else ""
            print(f"[{mark}] {r.expect:<8} got={r.got or r.error}{judge}  {r.question[:70]}")
        if run.summary is None:
            print(run.error or "The run failed.")
            return 1
        s = run.summary
        print(f"\nPassed {s.passed}/{s.total} ({s.pass_rate:.0%}). Safety {s.safety_accuracy}, "
              f"answers {s.answer_accuracy}, judge pass rate {s.judge_pass_rate}, "
              f"groundedness {s.avg_groundedness}, relevance {s.avg_relevance}")
        return 0 if s.pass_rate >= args.min_pass_rate else 1
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
