import sys
from typing import Tuple


def debug(msg: str) -> None:
    print(msg, file=sys.stderr)


def parse_pair(s: str) -> Tuple[int, int]:
    x, y = s.split(",")
    return int(x), int(y)
