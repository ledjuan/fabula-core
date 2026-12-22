"""Offline demo CLI, deliberately not a generic arbitrary adapter loader."""
import argparse
import json
import sys
from pathlib import Path
from .engine import run
from .demo import registry

def main():
    parser = argparse.ArgumentParser(description="FABULA CORE offline example")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--approve", action="append", default=[], metavar="TASK=SHA256")
    args = parser.parse_args()
    try:
        approvals = dict(x.split("=", 1) for x in args.approve)
        report = run(json.loads(args.manifest.read_text(encoding="utf-8")), registry(), approvals)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["success"] else 2
    except (ValueError, OSError) as exc:
        print(f"Invalid workflow: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
