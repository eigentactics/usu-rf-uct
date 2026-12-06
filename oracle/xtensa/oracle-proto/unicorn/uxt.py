# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Locate the pinned Unicorn Xtensa build and the ESP32-S3 toolchain; export the Unicorn API.

build_unicorn.sh makes the build: `<work>/tree` is the fork checked out at the commit pinned in
that script, `<work>/build` holds libunicorn.so and a stamp naming the commit it was built from.
<work> is $UXT_WORK, or `work/` beside this file.  Importing this module refuses a build whose
stamp is not the pinned commit, so a stale library cannot grade anything by accident.

For engine development only: UXT_TREE and UXT_BUILD point at another checkout and build, and
UXT_UNPINNED=1 accepts it without a matching stamp (a warning says so on stderr).
"""
import glob, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = re.search(r"^PIN=([0-9a-f]{40})$", (HERE / "build_unicorn.sh").read_text(), re.M).group(1)
WORK = Path(os.environ.get("UXT_WORK", HERE / "work"))
TREE = Path(os.environ.get("UXT_TREE", WORK / "tree"))
BUILD = Path(os.environ.get("UXT_BUILD", WORK / "build"))


def _check_pin():
    stamp = BUILD / "UNICORN_COMMIT"
    built = stamp.read_text().strip() if stamp.exists() else None
    if built == PIN:
        return
    what = f"{BUILD} was built from {built}" if built else f"{BUILD} has no UNICORN_COMMIT stamp"
    if os.environ.get("UXT_UNPINNED") == "1":
        print(f"uxt: WARNING: {what}, not the pinned {PIN} (UXT_UNPINNED=1)", file=sys.stderr)
        return
    raise ImportError(f"{what}; the pinned commit is {PIN}.  Run unicorn/build_unicorn.sh, or set "
                      f"UXT_UNPINNED=1 to use an engine build that is not the pinned one.")


_check_pin()
if not (BUILD / "libunicorn.so.2").exists():
    raise ImportError(f"no libunicorn.so.2 in {BUILD}: run unicorn/build_unicorn.sh")
os.environ["LIBUNICORN_PATH"] = str(BUILD)
sys.path.insert(0, str(TREE / "bindings/python"))

from unicorn import *                # noqa: E402,F401
from unicorn.xtensa_const import *   # noqa: E402,F401

TOOLS = Path(sorted(glob.glob(os.path.expanduser("~/.espressif/tools/xtensa-esp-elf/*/xtensa-esp-elf/bin")))[-1])
PFX = "xtensa-esp32s3-elf-"
PS_WOE, PS_UM, PS_EXCM, PS_CALLINC = 1 << 18, 1 << 5, 1 << 4, 3 << 16


def tool(name):
    return str(TOOLS / (PFX + name))
