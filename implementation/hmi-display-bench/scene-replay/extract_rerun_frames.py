"""Extraction of the candidate's logged values per frame (INC-HMI-001 slice 10b, the replay): red step.

The skeleton names the interface that the tests drive: a recording in, a frames file out. The reading follows in the
next commit.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    Path(argv[1]).write_text(json.dumps({"frames": []}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
