# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Which bodies return a two-register result (a0 and a1), from the catalog and the ledger.

Under the RV32 ilp32 ABI a uint64_t/int64_t/double result, or a struct of up to 8 bytes
returned by value, comes back in a0 (low word) and a1 (high word). Every verifier compares
a1 as part of the result when `pair_return(name)` is true:

  1. the catalog prototype (catalog.TARGETS[name][1]) is a two-register type, or
  2. the ledger entry's accepted C source defines `name` with a two-register return type, or
  3. `name` is in an explicit override set a verifier passes in (kept only for bodies
     whose catalog and C types cannot say it, with a comment there).

The catalog follows retail, not the C: where retail callers read a1 the catalog type was
corrected (evidence/ret64/README.md). evidence/ret64/find_ret64.py checks
the catalog against retail disassembly.
"""
from functools import lru_cache
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LEDGER = ROOT / "ledger/esp32c3.json"
HELPERS = ROOT / "targets/esp32c3/baseline/main/rate_helpers"
SUFFIX = re.compile(r"(\.(constprop|isra|part)\.\d+)+$")

# Types the ABI returns in a0:a1. rwip_time_t is the BT controller's {hs, hus} pair.
PAIR_TYPE = re.compile(r"^(?:const\s+)?(?:u?int64_t|(?:unsigned\s+|signed\s+)?long\s+long(?:\s+int)?|double|rwip_time_t)$")
C_DEF = (r"(?m)^[ \t]*(?:static\s+)?(?:inline\s+)?(?:__attribute__\(\([^)]*\)\)\s+)?(?:IRAM_ATTR\s+)?"
         r"([A-Za-z_][\w \t\*]*?)[ \t]*\b{}\s*\([^;{{]*\)\s*\{{")


def is_pair_type(text):
    return bool(text) and bool(PAIR_TYPE.match(re.sub(r"\s+", " ", text.strip())))


def c_return_type(path, name):
    """Return type of the definition of `name` in C file `path`, or None."""
    try:
        text = Path(path).read_text(errors="replace")
    except (OSError, TypeError):
        return None
    m = re.search(C_DEF.format(re.escape(name)), text)
    return re.sub(r"\s+", " ", m[1]).strip() if m else None


@lru_cache(maxsize=1)
def _ledger_sources():
    """symbol -> accepted C source paths, from the ledger."""
    try:
        entries = json.loads(LEDGER.read_text())["entries"]
    except (OSError, ValueError, KeyError):
        return {}
    out = {}
    for key, entry in entries.items():
        base = key.split("::", 1)[-1].split("@")[0]
        sec = entry.get("section") or ""
        names = {base, SUFFIX.sub("", base)}
        for prefix in (".text.", ".iram1."):
            if sec.startswith(prefix) and not sec[len(prefix):].isdigit():
                names.add(sec[len(prefix):])
        for option in (entry.get("source"), HELPERS / f"{base}.c", HELPERS / f"{SUFFIX.sub('', base)}.c"):
            if option and (ROOT / option).is_file():
                for n in names:
                    out.setdefault(n, set()).add(ROOT / option)
                break
    return out


@lru_cache(maxsize=None)
def ledger_pair(name):
    for path in sorted(_ledger_sources().get(name, ())):
        for n in (name, SUFFIX.sub("", name)):
            if is_pair_type(c_return_type(path, n)):
                return True
    return False


def catalog_pair(name):
    try:
        from catalog import TARGETS
    except ImportError:
        return False
    proto = TARGETS.get(name) or TARGETS.get(SUFFIX.sub("", name))
    return bool(proto) and is_pair_type(proto[1])


def pair_return(name, overrides=()):
    """True when `name`'s result is a0:a1 and a verifier must compare a1 too."""
    return name in overrides or catalog_pair(name) or ledger_pair(name)
