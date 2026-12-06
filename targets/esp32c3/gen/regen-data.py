#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Regenerate targets/esp32c3/gen/data/ from your own ESP-IDF v6.1.1 checkout.

The reconstructed C links against retail .data/.rodata/.bss objects that are transcribed
into C from the pinned archives. Those bytes are Espressif's, so they are not in this
repository: this script writes them from the archives in $IDF_PATH, using
data-manifest.json (object names and input sections only) and tools/gen-data-c.py.
tools/data_verify.py grades the result on a linked image.

usage: targets/esp32c3/gen/regen-data.py [--only SUBSTRING] [--check DIR] [-j N]

  --check DIR   compare the output with an existing data/ tree instead of keeping it
Requires IDF_PATH (sdk/fetch-and-verify.sh checks the pinned archive hashes first).
"""
import argparse
import concurrent.futures
import filecmp
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
GEN = REPO / "tools" / "gen-data-c.py"


def command(item, out):
    cmd = [sys.executable, "-B", str(GEN), item["archive"], item["member"], str(out)]
    cmd += [o["symbol"] for o in item["objects"] if "symbol" in o]
    for o in item["objects"]:
        if "local" in o:
            cmd += ["--local", f'{o["local"]}={o["section"]}' + (f'+{o["offset"]}' if o["offset"] else "")]
    for a in item.get("aliases", []):
        cmd += ["--alias", a]
    if item.get("header"):
        cmd += ["--header", item["header"]]
    return cmd


def postprocess(item, out):
    """Hand-kept details the generator does not write: weak definitions and a leading note."""
    if not item.get("weak") and not item.get("note"):
        return
    text = out.read_text()
    for name in item.get("weak", []):
        text = re.sub(r'__attribute__\(\(section\(("[^"]+"\)[^\n]*\n(?:const )?[\w ]+?\*?\s*' + re.escape(name) + r'\b)',
                      r'__attribute__((weak, section(\1', text, count=1)
    if item.get("note"):
        text = text.replace("#include <stdint.h>\n", "#include <stdint.h>\n" + item["note"] + "\n", 1)
    out.write_text(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="")
    ap.add_argument("--check", type=Path)
    ap.add_argument("-j", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if not os.environ.get("IDF_PATH"):
        sys.exit("IDF_PATH is not set: source $IDF_PATH/export.sh first")
    items = [i for i in json.loads((HERE / "data-manifest.json").read_text())["files"] if a.only in i["out"]]
    tmp = Path(tempfile.mkdtemp(prefix="regen-data-")) if a.check else None

    def run(item):
        out = (tmp / item["out"]) if tmp else (REPO / item["out"])
        r = subprocess.run(command(item, out), capture_output=True, text=True, cwd=REPO)
        if r.returncode:
            return item["out"], "error: " + (r.stderr.strip().splitlines() or ["?"])[-1]
        postprocess(item, out)
        if a.check:
            ref = a.check / Path(item["out"]).relative_to("targets/esp32c3/gen/data")
            return item["out"], "same" if ref.exists() and filecmp.cmp(ref, out, shallow=False) else "differs"
        return item["out"], "written"

    bad = 0
    with concurrent.futures.ThreadPoolExecutor(a.j) as ex:
        for out, status in ex.map(run, items):
            if status not in ("written", "same"):
                bad += 1
                print(f"{out}: {status}")
    print(f"{len(items) - bad}/{len(items)} files ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
