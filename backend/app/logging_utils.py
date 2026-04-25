"""Tiny step logger so the terminal narrates each pipeline stage."""
import sys
import time

_START = time.time()


def log(step: str, msg: str) -> None:
    dt = time.time() - _START
    print(f"[{dt:7.2f}s] [{step:<10}] {msg}", flush=True, file=sys.stderr)
