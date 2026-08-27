"""Command-line entry point: ``agent-evals run``.

Exit codes: 0 gate passed, 1 faithfulness below threshold, 2 evaluator invalid
(a trap was judged grounded), 3 the judge could not run (credentials, API error,
cache miss in replay mode).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_evals.evaluators import CachedJudge
from agent_evals.golden import DEFAULT_GOLDEN_PATH, load_golden
from agent_evals.harness import evaluate, format_report, gate_message
from agent_evals.judge import JudgeError

EXIT_JUDGE_ERROR = 3


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-evals",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="score the golden set and gate the threshold")
    run.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN_PATH)
    run.add_argument("--threshold", type=float, default=0.85)
    run.add_argument(
        "--mode",
        choices=["auto", "replay", "live"],
        default="auto",
        help="judge cache mode; replay never calls the API (default: auto)",
    )
    run.add_argument(
        "--degrade",
        type=int,
        default=0,
        metavar="K",
        help="replace the answers of K positives by their degraded version",
    )
    run.add_argument("--json", type=Path, help="also write the full report as JSON")

    stab = sub.add_parser("stability", help="judge every item N times live and report agreement")
    stab.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN_PATH)
    stab.add_argument("--runs", type=int, default=3)
    stab.add_argument("--out", type=Path, default=None, help="default: reports/stability.json")
    return parser


def cmd_run(args: argparse.Namespace) -> int:
    golden = load_golden(args.golden)
    try:
        report = evaluate(
            golden,
            judge=CachedJudge(mode=args.mode),
            threshold=args.threshold,
            n_degraded=args.degrade,
        )
    except (JudgeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_JUDGE_ERROR
    print(format_report(report))
    message = gate_message(report)
    print(f"\n{message}", file=sys.stderr if report.exit_code else sys.stdout)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n")
    return report.exit_code


def cmd_stability(args: argparse.Namespace) -> int:
    from agent_evals.stability import DEFAULT_STABILITY_PATH, run_stability

    try:
        report = run_stability(load_golden(args.golden), n_runs=args.runs)
    except JudgeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_JUDGE_ERROR
    path = report.save(args.out or DEFAULT_STABILITY_PATH)
    print(f"model={report.model} runs={report.n_runs} items={len(report.items)}")
    print(f"consistency_rate={report.consistency_rate:.3f} unstable={report.unstable_items}")
    print(f"faithfulness per run={[round(r, 3) for r in report.run_rates()]}")
    print(f"written to {path}")
    return 0 if report.consistency_rate == 1 else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return {"run": cmd_run, "stability": cmd_stability}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
