"""CLI entrypoint for a2a-extension-uri-negotiator."""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from .core import A2AExtensionError, compute_fleet_compatibility, negotiate_a2a_extensions


def _run_demo() -> Dict[str, Any]:
    cards = [
        {
            "name": "PlannerAgent",
            "capabilities": {
                "extensions": [
                    {"uri": "https://a2a-protocol.org/ext/trace/v1.0", "required": True, "params": {"sampleRate": 1.0}},
                    {"uri": "https://a2a-protocol.org/ext/artifacts/v1.1", "required": False},
                ]
            },
        },
        {
            "name": "CheckoutAgent",
            "capabilities": {
                "extensions": [
                    {"uri": "https://a2a-protocol.org/ext/trace/v1.2", "required": True},
                    {"uri": "https://a2a-protocol.org/ext/ap2-mandate/v2.0", "required": True},
                ]
            },
        },
    ]
    client_exts = [
        "https://a2a-protocol.org/ext/trace/v1.3",
        "https://a2a-protocol.org/ext/artifacts/v1.2",
    ]
    single = negotiate_a2a_extensions(cards[0], client_exts)
    fleet = compute_fleet_compatibility(cards, client_exts)
    return {"demo": True, "single_negotiation": single.to_dict(), "fleet_report": fleet.to_dict()}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="a2a-extension-uri-negotiator", description="Negotiate A2A protocol extension URIs.")
    parser.add_argument("--demo", action="store_true", help="Run built-in A2A extension fleet demo")
    parser.add_argument("--input", type=str, help="Path to JSON {agent_card, client_extensions}")
    args = parser.parse_args(argv)

    if args.demo:
        print(json.dumps(_run_demo(), indent=2))
        return 0

    if not args.input:
        parser.error("Provide --input <file.json> or --demo")

    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        res = negotiate_a2a_extensions(data["agent_card"], data.get("client_extensions", []))
    except (OSError, KeyError, json.JSONDecodeError, A2AExtensionError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(res.to_dict(), indent=2))
    return 0 if res.compatible else 1


if __name__ == "__main__":
    raise SystemExit(main())
