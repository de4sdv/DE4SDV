"""Format check of the driving candidate's Rerun recordings (INC-HMI-001 slice 10b, the replay): red step.

The skeleton names the interface that the tests drive: one report entry per file named on the command line. The
reading itself follows in the next commit.
"""

from __future__ import annotations

import json
import sys


def main(argv: list[str]) -> int:
    print(json.dumps({"files": [{} for _ in argv]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
