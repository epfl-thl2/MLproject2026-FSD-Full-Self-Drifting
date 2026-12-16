"""Record a manually driven lap and prepare randomly sampled branch anchors."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from Project2.prediction.src.lap_recorder import main as legacy_main


def main(argv=None):
    args=list(sys.argv[1:] if argv is None else argv)
    if '--from-countdown' in args:
        from Project2.prediction.collection.launch_manual import main as countdown_main
        args.remove('--from-countdown')
        return countdown_main(args)
    return legacy_main(args)

if __name__ == "__main__":
    raise SystemExit(main())
