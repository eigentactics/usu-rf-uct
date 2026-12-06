# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Distinct-return second pass for verify.py (gret; verifier-audit-01 class G, section-g.md).

In wave53..57 every stubbed callee without a ret_by_cb entry for the case returns the same word:
wave54..57 read the one RET_SLOT word, wave53 a per-callee RET_MAP slot that a case fills alike
for every call. C that sends the wrong call's result onward (the call trace and its arguments
unchanged) then passes: G2 swaps the two halves of r_lld_cca_chan_perm, G3 reports the power
index instead of the dBm value, G5 returns the wrong call's result.

The pass re-runs a case, on retail and candidate alike, with every such call answered with a
word of its own. The families' fallback sites call word(machine, callback, cpu, default):

  - no tracker, or a main-pass tracker (active=False): return `default`, the family's own
    RET_SLOT / RET_MAP word, unchanged (a main-pass tracker only counts the call);
  - the pass (active=True): call n of callee c in case i returns
        ENV_BUF + 0x800 + 0x24 * k,  k = (crc32(c) + 7 * n + 13 * i + j) % 64
    with j = 0, 1, .. the first that passes the map check below and that no earlier call of the
    run got (so the first 64 calls of a run get 64 distinct words; past that, words repeat). The
    words are aligned pointers into ENV_BUF (the shared word already is one: 0x425800), varied
    per callee, per call and per case, with 64 distinct low bytes for results truncated to
    uint8_t.

Map check (as altfill's): against the machine's live cpu.mem_regions(), the word itself must lie
in a writable mapped region (never the read-only CODE window, or ROM), and the windows of the
word stored twice in a row (`w || w`) at alignments 1..3, which are made of pass bytes only, may
not be mapped at all. When no k passes, the call keeps `default` and the case is Skip (reason in
the receipt), never compared.

A case's own ret_by_cb entries are untouched: the families consult them before the fallback, so
the pass never reads or wraps ret_by_cb. Modelled stubs (plf_slot_188, the soft-float and bit
helpers, hdl-to-id, printf, per-body constant answers) are not fallback sites and keep their
answers.

The main pass's machines carry a counting tracker: a case where neither retail nor the
candidate reached a fallback site would repeat the main pass and is Unchanged, never re-run.
The pass only compares; it never counts for branch coverage, exemptions or the negative control.
"""
import zlib

FAMILIES = ("wave53", "wave54", "wave55", "wave56", "wave57")
ENV_BUF = 0x425000
BASE = ENV_BUF + 0x800
STRIDE = 0x24
SLOTS = 64


class Unchanged(Exception):
    """Neither side reached a fallback site in the main pass: the run would repeat it."""


class Skip(Exception):
    """The pass cannot be applied to this case safely (reason in the message)."""


def candidates(callee, n, index):
    """The pass's words for call n of `callee` in case `index`, in order of preference."""
    start = zlib.crc32(callee.encode()) + 7 * n + 13 * index
    return [BASE + STRIDE * ((start + j) % SLOTS) for j in range(SLOTS)]


def _region(regions, value):
    for begin, end, perms in regions:
        if begin <= value <= end:
            return perms
    return None


def map_ok(regions, word, write_prot=2):
    """True if `word` may be returned: the aligned word lies in a writable mapped region, and
    every unaligned window of `word || word` is unmapped. `regions` is cpu.mem_regions()."""
    perms = _region(regions, word)
    if perms is None or not perms & write_prot:
        return False
    pair = word.to_bytes(4, "little") * 2
    return all(_region(regions, int.from_bytes(pair[s:s + 4], "little")) is None for s in (1, 2, 3))


class Tracker:
    """Per Machine. active=False: count fallback calls (main pass). active=True: the pass."""

    def __init__(self, cpu, active, write_prot=2):
        self.cpu, self.active, self.write_prot = cpu, active, write_prot
        self.reset(0)

    def reset(self, index):
        self.index = index
        self.calls = 0
        self.per_callee = {}
        self.applied = []
        self.used = set()
        self.problem = None
        self._regions = None

    def answer(self, callback, default):
        n = self.per_callee.get(callback, 0)
        self.per_callee[callback] = n + 1
        self.calls += 1
        if not self.active:
            return default
        if self._regions is None:
            self._regions = list(self.cpu.mem_regions())
        words = [w for w in candidates(callback, n, self.index) if map_ok(self._regions, w, self.write_prot)]
        fresh = [w for w in words if w not in self.used]
        if words:
            value = (fresh or words)[0]
            self.used.add(value)
            self.applied.append((callback, n, value))
            return value
        self.problem = self.problem or f"{callback} call {n}: no gret word passes the map check"
        return default

    def finish(self):
        """After a pass run: Skip if a call could not be given a word of its own."""
        if self.problem:
            raise Skip(self.problem)


def word(machine, callback, cpu, default):
    """The return word of a family fallback site. `default` (the family's RET_SLOT / RET_MAP
    word) unless `machine` runs the gret pass."""
    tracker = getattr(machine, "gret", None)
    if tracker is None:
        return default
    return tracker.answer(callback, default)
