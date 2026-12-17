"""Run, score, or audit the three scenes outside the original evaluation fixture."""
import argparse
import sys

import audit_final
import evaluate_final
import shooting_day
from tools import SCENES


def main():
    commands = {"run": shooting_day.main, "score": evaluate_final.main, "audit": audit_final.main}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    args, remaining = parser.parse_known_args(sys.argv[1:2])
    SCENES.update({
        "gallery_open": "gallery_open.txt",
        "gallery_close": "gallery_close.txt",
        "market_setup": "market_setup.txt",
    })
    sys.argv[1:] = remaining + sys.argv[2:]
    return commands[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
