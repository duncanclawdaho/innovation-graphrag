from __future__ import annotations

import argparse
import json
import sys

from innovation_graphrag.ingestion.openalex import OpenAlexClient, OpenAlexError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="innovation-openalex",
        description="Fetch normalized works from OpenAlex using filter expressions.",
    )
    parser.add_argument(
        "--filter",
        dest="filter_expr",
        required=True,
        help='OpenAlex filter expression, e.g. "concepts.id:C2778407487"',
    )
    parser.add_argument("--per-page", type=int, default=100, help="Results per page")
    parser.add_argument("--max-pages", type=int, default=None, help="Max pages to fetch")
    parser.add_argument("--max-results", type=int, default=50, help="Max normalized works to print")
    parser.add_argument(
        "--mailto",
        default=None,
        help="Optional contact email sent to OpenAlex via mailto parameter",
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty print JSON (default is one JSON object per line)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    client = OpenAlexClient(mailto=args.mailto)

    try:
        works = client.iter_works(
            filter_expr=args.filter_expr,
            per_page=args.per_page,
            max_pages=args.max_pages,
            max_results=args.max_results,
        )
        for work in works:
            if args.pretty:
                print(json.dumps(work.to_dict(), indent=2, ensure_ascii=False))
            else:
                print(json.dumps(work.to_dict(), ensure_ascii=False))
    except OpenAlexError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
