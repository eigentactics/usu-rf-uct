# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Mesh state cases: libmesh bodies run with topology, root and power-save state set in domain.

Eleven wave50/wave51 LAYOUT globals are linked by verify.build's shared section list
(g_mesh_is_root at ARENA+0x367c, g_mesh_topology +0x3be0, ...), so until
libmesh-layout-01 their LAYOUT offsets were dead and no case set them: every body saw
the arena fill there (g_mesh_is_root 0x38, wave50's g_mesh_topology 0x06882ce2). LAYOUT
now names the linked addresses (evidence/libmesh-layout-01/).

The generic base loops of case_families/wave50.py and wave51.py still leave these globals
alone (LINKED). Their convention gives every small LAYOUT global the same value, idx & 3,
in a base case, which would tie root and topology to every other flag (is_root set only
when g_is_mesh_started, g_is_wifi_connected, ... are set too) and use values outside the
domain (2 and 3 for a bool or the two-value topology enum). Moving LAYOUT with that
convention lost 36 bodies' retail branch outcomes (the 2026-11-29 attempt). So the base
cases keep exactly the state they always had, and the searched cases stored against them
keep their meaning.

Instead, cases() gives each body that reads one of these globals (relocations of its
retail section) every generic base case again, once for each combination of the values
below that the body reads. The values come from retail's writers, not from the C:

- g_mesh_is_root: 0 or 1. Retail stores only zero, li 1, or a 0/1 register
  (mesh_set_type, mesh_set_parent +0x4a4, esp_mesh_clear_parent.part.0 +0xa6,
  mesh_nwk_manual_networking +0x7c, mesh_nwk_task_main +0x224c, ...).
- g_mesh_topology: MESH_TOPO_TREE 0 or MESH_TOPO_CHAIN 1. esp_mesh_set_topology stores
  a0 only after `bltu 1, a0` rejects larger values; esp_mesh_init stores 0.
- g_mesh_init_ps_type: 0 or 1. esp_mesh_stop stores 0; every reader tests it with
  beqz/snez (esp_mesh_is_ps_enabled, mesh_sta_auth_expire_time, ...).
- g_mesh_is_started: 0 or 1 (a bool in ieee80211_mesh_quick.o, .dram1.2, 1 byte).

The four binary globals take the four (root, topology) combinations; the PS type is
root XOR topology and the started flag its complement. Any two of root, topology and
either flag thus meet in all four combinations over a base case's repeats (an
orthogonal array of strength 2). The two flags are never read by the same body. The other moved
globals are not state; their readers get the value the generic loops give every other
LAYOUT global of their kind: esp_mesh_appie the bufs[5] pointer, esp_mesh_ps_duty zero,
esp_mesh_quick_funcs the mesh function-pointer table, g_wifi_global_lock bufs[4] in odd
base cases and NULL in even ones. Identical repeats are dropped. These cases replace the
layout_linked.py repeats of 2026-11-29, which copied the idx & 3 values."""
import functools
import subprocess
from struct import pack

# Arena offsets and sizes as both images link them (layout_audit.py), per family.
LINKED = {
    "wave50": {"g_mesh_init_ps_type": (0x3be8, 4), "g_mesh_is_root": (0x367c, 1),
               "g_mesh_topology": (0x3be0, 4)},
    "wave51": {"esp_mesh_appie": (0x3bc0, 4), "esp_mesh_ps_duty": (0x3bc4, 27),
               "esp_mesh_quick_funcs": (0x3b00, 176), "g_mesh_init_ps_type": (0x3be8, 4),
               "g_mesh_is_root": (0x367c, 1), "g_mesh_is_started": (0x3be4, 1),
               "g_mesh_topology": (0x3be0, 4), "g_wifi_global_lock": (0x844, 4)},
}
GENERIC = 12  # the generic base cases come first in both families' case lists
COMBOS = (  # (g_mesh_is_root, g_mesh_topology, g_mesh_init_ps_type, g_mesh_is_started)
    (0, 0, 0, 1),
    (1, 0, 1, 0),
    (0, 1, 1, 0),
    (1, 1, 0, 1),
)
BINARY = ("g_mesh_is_root", "g_mesh_topology", "g_mesh_init_ps_type", "g_mesh_is_started")


@functools.lru_cache(maxsize=None)
def _sdk_root():
    from packet import sdk_archive  # tools/leaf-campaign (on verify.py's path)
    return sdk_archive().parents[4]


@functools.lru_cache(maxsize=None)
def reads(name):
    """The LINKED globals the body's retail section refers to (relocations)."""
    import io
    from elftools.elf.elffile import ELFFile
    from elftools.elf.relocation import RelocationSection
    from catalog import TARGETS, archive_for
    member, _, _, family, _ = TARGETS[name]
    _, rel, _ = archive_for(member, family)
    data = subprocess.check_output(["ar", "p", _sdk_root() / rel, member])
    elf = ELFFile(io.BytesIO(data))
    symtab = elf.get_section_by_name(".symtab")
    index = next((s["st_shndx"] for s in symtab.iter_symbols()
                  if s.name == name and isinstance(s["st_shndx"], int)), None)
    if index is None:
        return frozenset()
    names = set()
    for sec in elf.iter_sections():
        if isinstance(sec, RelocationSection) and sec["sh_info"] == index:
            names.update(symtab.get_symbol(r["r_info_sym"]).name for r in sec.iter_relocations())
    return frozenset(names & set(LINKED[family]))


def values(family, sym, combo, idx, arena, cb):
    """Bytes for `sym` in the repeat of generic base case `idx` under COMBOS[combo]."""
    _, size = LINKED[family][sym]
    if sym in BINARY:
        return bytes([COMBOS[combo][BINARY.index(sym)]]) + bytes(size - 1)
    bufs = [arena + 0x2800 + i * 0x180 for i in range(6)]
    if sym == "esp_mesh_appie":
        return pack("<I", bufs[5])
    if sym == "esp_mesh_quick_funcs":
        return b"".join(pack("<I", cb.ADDR_MAP[f"mesh_fp_{i * 4}"]) for i in range(16))
    if sym == "g_wifi_global_lock":
        return pack("<I", bufs[4] if idx & 1 else 0)
    return bytes(size)  # esp_mesh_ps_duty


def cases(name, family, base, arena):
    """Generic base cases repeated with the state globals the body reads set in domain."""
    syms = reads(name)
    if not syms:
        return
    import importlib
    from targets import CaseMemory
    cb = importlib.import_module(f"{family}_callbacks")
    seen = set()
    combos = range(len(COMBOS)) if syms & set(BINARY) else (0,)
    for idx, (args, memory) in enumerate(base[:GENERIC]):
        for combo in combos:
            out = bytearray(memory)
            for sym in sorted(syms):
                off, _ = LINKED[family][sym]
                data = values(family, sym, combo, idx, arena, cb)
                out[off:off + len(data)] = data
            key = (tuple(args), bytes(out))
            if key in seen:
                continue
            seen.add(key)
            if isinstance(memory, CaseMemory):
                copy = CaseMemory(out)
                for attr in ("overlay", "ret_by_cb", "fill_by_cb"):
                    if attr in vars(memory):
                        setattr(copy, attr, getattr(memory, attr))
                yield tuple(args), copy
            else:
                yield tuple(args), bytes(out)
