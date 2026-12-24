"""Command line entry point: `uv run pandemic-sim <command>`."""

from __future__ import annotations

import argparse
import json

from .config import OUTPUT_DIR, REPORT_DIR, SimulationConfig


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pandemic-sim", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="download the data if needed and start the API")
    serve.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to reach it from a phone")
    serve.add_argument("--port", type=int, default=8000)
    simulate = commands.add_parser("simulate", help="run one simulation and write the HTML page")
    simulate.add_argument("--seed", type=int, default=SimulationConfig.seed)
    simulate.add_argument("--days", type=int, default=SimulationConfig.days)
    commands.add_parser("data", help="download the patient dataset")
    commands.add_parser("train", help="train the risk model on all patients")
    commands.add_parser("evaluate", help="cross-validate the model and its baselines")
    commands.add_parser("sensitivity", help="vary the seed and the simulation settings")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _parser().parse_args(argv)

    # Imported here so that `--help` stays fast.
    from . import data, risk_model

    data.download()
    if args.command == "data":
        print(f"Dataset ready: {data.PATIENT_DATA}")
        return
    if args.command == "serve":
        import uvicorn

        from .api import create_app

        uvicorn.run(create_app(), host=args.host, port=args.port)
        return

    patients = data.load_patients()
    if args.command == "train":
        risk_model.train(patients)
        print(f"Model written to {risk_model.MODEL_FILE}")
    elif args.command == "evaluate":
        from . import evaluate

        report = evaluate.run(patients)
        for name, scores in report["cross_validation"].items():
            print(f"{name:45s} AUC {scores['auc']:.3f}  Brier {scores['brier']:.3f}")
        print(f"Full report: {REPORT_DIR / 'model_evaluation.json'}")
    else:
        risks = risk_model.predict_risk(risk_model.load_model(), data.build_features(patients))
        if args.command == "sensitivity":
            from . import sensitivity

            sensitivity.run(risks)
            print(f"Full report: {REPORT_DIR / 'sensitivity.json'}")
        else:
            from .render import write_html
            from .simulation import Simulation

            result = Simulation(risks, SimulationConfig(seed=args.seed, days=args.days)).run()
            print(json.dumps(result.summary, indent=2))
            print(f"Open {write_html(result, OUTPUT_DIR / 'simulation.html')}")


if __name__ == "__main__":
    main()
