"""Entry point for Snake 2P.

Launch: `uv run snake-2p` from the repo root (or `uv run python -m snake2p`).

Headless launch check (the AGENTS.md verification seam): set
SDL_VIDEODRIVER=dummy and SDL_AUDIODRIVER=dummy, then run with --smoke; the
app drives the full screen flow (Menu -> name entry -> Match, pause, result)
and a bounded number of Match ticks headlessly, then exits cleanly.
"""

import argparse
import sys

from snake2p.presentation.app import App


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="snake-2p",
        description="Snake 2P — a two-player Snake duel.",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="headless launch check: drive the screens and duel logic, then exit",
    )
    args = parser.parse_args(argv)
    return App(smoke=args.smoke).run()


if __name__ == "__main__":
    sys.exit(main())