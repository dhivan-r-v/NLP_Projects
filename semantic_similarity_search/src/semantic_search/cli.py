"""Command line interface.

python -m semantic_search profile
python -m semantic_search train
python -m semantic_search evaluate
python -m semantic_search search "doctor prescribes medicine" --top-k 5
python -m semantic_search search            (interactive)
python -m semantic_search serve             (web page at http://127.0.0.1:8000)
"""

from __future__ import annotations

import argparse
import logging
import sys
from typing import List, Optional

import pandas as pd

from semantic_search.config import AppConfig, load_config
from semantic_search.errors import SemanticSearchError
from semantic_search.evaluation.evaluator import evaluate_bundle, load_eval_queries
from semantic_search.logging_config import setup_logging
from semantic_search.models.artifacts import load_model_bundle
from semantic_search.pipelines.training import run_profile, run_training
from semantic_search.service import METHODS, SearchService

logger = logging.getLogger("semantic_search.cli")


def format_results(results: pd.DataFrame, snippet_chars: int = 160) -> str:
    if results.empty:
        return "No results."
    lines = []
    for row in results.itertuples():
        lines.append(f"{row.rank}. [{row.score:.3f}] {row.title}  ({row.category}, id {row.doc_id})")
        lines.append(f"     keywords: {row.keywords}")
        lines.append(f"     {' '.join(row.text.split())[:snippet_chars]}...")
    return "\n".join(lines)


def cmd_profile(config: AppConfig, args: argparse.Namespace) -> int:
    run_profile(config)
    return 0


def cmd_train(config: AppConfig, args: argparse.Namespace) -> int:
    result = run_training(config)
    print(f"\nModel saved to: {result['model_path']}")
    if result["metrics"] is not None:
        print(f"\nEvaluation (k={config.evaluation.k}):\n{result['metrics']}")
    return 0


def cmd_evaluate(config: AppConfig, args: argparse.Namespace) -> int:
    bundle = load_model_bundle(config.resolve(config.paths.model_file))
    queries = load_eval_queries(config.resolve(args.queries or config.evaluation.queries_file))
    k = args.k or config.evaluation.k
    summary, per_query = evaluate_bundle(bundle, queries, k)

    reports_dir = config.resolve(config.paths.reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(reports_dir / "metrics.csv")
    print(f"Evaluation on {len(bundle['test_doc_ids']):,} test documents (k={k}):\n")
    print(summary)
    print("\nSemantic, per query:")
    print(per_query["semantic"].round(3).to_string(index=False))
    return 0


def cmd_search(config: AppConfig, args: argparse.Namespace) -> int:
    service = SearchService.from_file(config.resolve(args.model or config.paths.model_file))
    top_k = args.top_k or config.search.default_top_k

    if args.query:
        print(format_results(service.search(args.query, top_k, args.method)))
        return 0

    print(f"Loaded {service.document_count:,} documents. Type 'exit' to quit.")
    while True:
        try:
            query = input("\nQuery: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if query.lower() in {"exit", "quit"}:
            break
        if query:
            print(format_results(service.search(query, top_k, args.method)))
    return 0


def cmd_serve(config: AppConfig, args: argparse.Namespace) -> int:
    try:
        import uvicorn
    except ImportError:
        logger.error("Web dependencies missing. Run: pip install -r requirements.txt")
        return 1
    from semantic_search.api.app import create_app

    print(f"Open http://{args.host}:{args.port} in your browser (Ctrl+C to stop)")
    uvicorn.run(create_app(args.config), host=args.host, port=args.port, log_level="warning")
    return 0


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", default="configs/config.yaml", help="path to the YAML config")
    common.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ERROR")

    parser = argparse.ArgumentParser(prog="semantic_search",
                                     description="Meaning-based document search.")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("profile", parents=[common], help="summarise the dataset")
    commands.add_parser("train", parents=[common], help="train, evaluate and save the model")

    evaluate = commands.add_parser("evaluate", parents=[common], help="evaluate the saved model")
    evaluate.add_argument("--queries", help="evaluation queries YAML (default from config)")
    evaluate.add_argument("--k", type=int, help="number of results to score (default from config)")

    search = commands.add_parser("search", parents=[common], help="search the saved model")
    search.add_argument("query", nargs="?", help="omit for an interactive prompt")
    search.add_argument("--top-k", type=int, help="number of documents to return")
    search.add_argument("--method", choices=METHODS, default="semantic")
    search.add_argument("--model", help="path to a model pickle (default from config)")

    serve = commands.add_parser("serve", parents=[common], help="start the web page")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    return parser


HANDLERS = {"profile": cmd_profile, "train": cmd_train,
            "evaluate": cmd_evaluate, "search": cmd_search, "serve": cmd_serve}


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.log_level)
    try:
        config = load_config(args.config)
        return HANDLERS[args.command](config, args)
    except (SemanticSearchError, FileNotFoundError, ValueError) as error:
        logger.error("%s", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())
