# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Keep oracle/rv32 off sys.path between test modules.

rv32-capacity has its own queue.py. A test that leaves that directory on sys.path, or leaves its
queue.py in sys.modules["queue"], breaks every later test in the same
`python -m unittest discover -s tools` run that needs the stdlib queue (two merge-gate failures
on 2026-11-30). Tests that need rv32-capacity helpers import them inside `rv32_capacity()` and, if
those helpers import more modules lazily while the tests run, put the path back for the module's
own tests only with `setUpModule = enter` / `tearDownModule = leave`.
test_no_syspath_leak.py checks every test module.
"""
import contextlib
import queue as _stdlib_queue  # cached before any rv32-capacity path entry exists
import sys
from pathlib import Path

RV32_CAPACITY = Path(__file__).resolve().parent / "rv32-capacity"


@contextlib.contextmanager
def rv32_capacity(*extra):
    """rv32-capacity (and any `extra` directories) on sys.path for the block; then sys.path and
    sys.modules["queue"] exactly as they were."""
    saved_path = list(sys.path)
    saved_queue = sys.modules.get("queue", _stdlib_queue)
    for p in reversed((RV32_CAPACITY, *extra)):
        sys.path.insert(0, str(p))
    try:
        yield
    finally:
        sys.path[:] = saved_path
        sys.modules["queue"] = saved_queue


_stack = []


def enter(*extra):
    """setUpModule helper: rv32-capacity on sys.path while this module's tests run."""
    cm = rv32_capacity(*extra)
    cm.__enter__()
    _stack.append(cm)


def leave():
    """tearDownModule helper: undo the matching enter()."""
    _stack.pop().__exit__(None, None, None)
