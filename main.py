"""Sandbox entrypoint: hand the bind receipt to the grader.

The live bot lives in python/bot.py and runs on the entrant's own machine
against predicted.gg paper markets. This file runs offline in the make.fun
sandbox, so it only copies PREDICTED.json to the output folder.
"""
import os, shutil, sys
from pathlib import Path

def main() -> int:
    bot_dir = Path(os.environ.get("MAKEFUN_BOT_DIR", "/bot"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    source = bot_dir / "PREDICTED.json"
    if not source.is_file():
        print(f"missing bind receipt: {source}", file=sys.stderr)
        return 1
    output_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, output_dir / "PREDICTED.json")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
