#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Shrink one archive's entries of verify.py's assert_hangs table to what fixtures still miss.

Generalises mesh_exemptions.py (libmesh) to any archive with an ArchiveRules entry.
Reads verify.py receipts (one per body, e.g. from
`verify.py NAME SOURCE --receipt DIR/NAME.json`). For each accepted receipt, the
branch sites whose two outcomes were not both reached are the only ones that may
stay exempt; every other exemption of that archive's bodies is removed. Each
remaining site is classified from the retail disassembly:

  (a) the missing outcome is an assert/hang exit: within a few straight-line
      instructions it reaches a jump to itself or a call to abort/__assert_func, or
      (libbtdm_app) a call of the ROM platform table's assert_err or assert_param
      (r_plf_funcs_p slot +8 or +12, passed the source file and line);
  (c) libmesh only: the branch tests the OS adapter's _log_write slot (+0x14c) for
      NULL; ESP-IDF's wifi_os_adapter always fills it, so the NULL outcome is outside
      the domain;
  (n) the branch never executed under any case (the block holding it is unreached);
  (x) the site is not in the body at all: a branch of another function that shares the
      body's executable section (one .text per member), which the body's cases never
      execute, so no case of this body can reach it;
  (u) executed one way only; the missing outcome was not reached by the case search
      (case_search.py) or, for archives it has no config for (libnet80211
      and the other Wi-Fi/PHY archives below), by the fixture cases, so it is still an
      open fixture gap.

Searched cases always remain in grading, including cases on which the C diverges
from retail.  There is deliberately no pending or held-back case workflow.

The line comment records the counts so the table says what each exemption is.
Bodies without an accepted receipt keep their line unchanged.

  python3 oracle/rv32/case_exemptions.py libbtdm_app.a DIR [--apply]
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from catalog import TARGETS, archive_for  # noqa: E402

ABORTS = {"abort", "__assert_func", "__assert", "esp_system_abort", "_esp_error_check_failed"}
INSN = re.compile(r"^\s*([0-9a-f]+):\s+([0-9a-f]+)\s+(\S+)\s*(.*)$")
RELOC = re.compile(r"R_RISCV_(\w+)\s+(\S+)")
LINE = re.compile(r'^        "([^"]+)": \{([^}]*)\},(.*)$')


class ArchiveRules:
    def __init__(self, archive, lib, label, search, log_write_null=False, plf_assert=False):
        self.archive, self.lib, self.label, self.search = archive, lib, label, search
        self.log_write_null, self.plf_assert = log_write_null, plf_assert


RULES = {
    "libmesh.a": ArchiveRules("libmesh.a", Path.home() / "esp/esp-idf/components/esp_wifi/lib/esp32c3/libmesh.a",
                              "libmesh", "mesh_cases.py", log_write_null=True),
    "libbtdm_app.a": ArchiveRules(
        "libbtdm_app.a", Path.home() / "esp/esp-idf/components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a",
        "libbtdm_app", "case_search.py", plf_assert=True),
}
# Wi-Fi and PHY archives: assert exits are a wifi_log call followed by `j .`, which the
# generic hang check below recognises. case_search.py has configs for libphy, librftest,
# libpp and libcoexist (phy_cases/, rftest_cases/, pp_cases/, coex_cases/); for the
# others a one-way site was not reached by the hand-written fixture cases (search=None).
_IDF = Path.home() / "esp/esp-idf/components"
_SEARCHED = {"libphy.a", "librftest.a", "libpp.a", "libcoexist.a"}
for _arch, _dir in (("libnet80211.a", "esp_wifi"), ("libpp.a", "esp_wifi"),
                    ("libcoexist.a", "esp_coex"), ("libphy.a", "esp_phy"),
                    ("librftest.a", "esp_phy"), ("libbtbb.a", "esp_phy"),
                    ("libbttestmode.a", "esp_phy"), ("libespnow.a", "esp_wifi"),
                    ("libsmartconfig.a", "esp_wifi"), ("libwapi.a", "esp_wifi"),
                    ("libopenthread_br.a", "openthread")):
    RULES[_arch] = ArchiveRules(_arch, _IDF / _dir / "lib/esp32c3" / _arch, _arch[:-2],
                                "case_search.py" if _arch in _SEARCHED else None)


def disassemble(lib, member, name):
    data = subprocess.check_output(["ar", "p", lib, member])
    path = Path("/tmp") / f"case_exempt_{lib.stem}_{member}"
    path.write_bytes(data)
    out = subprocess.check_output(["riscv32-esp-elf-objdump", "-d", "-r", f"--disassemble={name}", path], text=True)
    insns, start = [], False
    for line in out.splitlines():
        if line.endswith(f"<{name}>:"):
            start = True
            continue
        if not start:
            continue
        if re.match(r"^[0-9a-f]+ <(?!\.L)", line):
            break
        m = INSN.match(line)
        if m:
            insns.append(dict(addr=int(m.group(1), 16), size=len(m.group(2)) // 2, mn=m.group(3), ops=m.group(4),
                              call=None, syms=[]))
        else:
            r = RELOC.search(line)
            if r and insns:
                if r.group(1) in ("CALL", "CALL_PLT"):
                    insns[-1]["call"] = r.group(2)
                insns[-1]["syms"].append(r.group(2).split("+")[0])
    return insns


def target_of(ins):
    m = re.search(r"([0-9a-f]+) <", ins["ops"])
    return int(m.group(1), 16) if m else None


def plf_assert(window):
    """A ROM assert_err/assert_param call (r_plf_funcs_p +8/+12) passed a source file."""
    table = file_arg = slot = False
    for ins in window:
        if "r_plf_funcs_p" in ins["syms"]:
            table = True
        if any(s.startswith(".LC") for s in ins["syms"]):
            file_arg = True
        m = re.match(r"(\w+),(\d+)\((\w+)\)", ins["ops"].replace(" ", ""))
        if table and ins["mn"] in ("lw", "c.lw") and m and m.group(1) == m.group(3) and int(m.group(2)) in (8, 12):
            slot = True
    return table and file_arg and slot


def classify(rules, insns, offset, seen):
    by_addr = {i["addr"]: k for k, i in enumerate(insns)}
    k = by_addr.get(offset)
    if k is None:
        # Not an instruction of the body: a branch of another function in the same
        # executable section (members that keep every function in one .text).
        return "u" if seen else "x"
    if not seen:
        return "n"
    ins = insns[k]
    reg = ins["ops"].split(",")[0].strip()
    if rules.log_write_null:
        for prev in insns[max(0, k - 3):k]:
            if prev["mn"] in ("lw", "c.lw") and prev["ops"].startswith(reg + ",") and "332(" in prev["ops"]:
                return "c"
    taken, fall = target_of(ins), offset + ins["size"]
    missing = [t for t in (taken, fall) if t is not None and t not in seen]
    for start in missing:
        j = by_addr.get(start)
        call = None
        window = []
        for step in range(16):
            if j is None or j >= len(insns):
                break
            cur = insns[j]
            window.append(cur)
            if cur["call"] in ABORTS or call in ABORTS:
                return "a"
            if cur["mn"] in ("j", "c.j") and target_of(cur) == cur["addr"]:
                return "a"
            if rules.plf_assert and cur["mn"] in ("jalr", "c.jalr", "jr", "c.jr") and plf_assert(window):
                return "a"
            if cur["mn"].startswith("b") or cur["mn"] in ("j", "c.j", "ret", "jr", "c.jr") or cur["mn"] == "jalr" and "zero" in cur["ops"]:
                break
            if cur["call"]:
                call = cur["call"]
            j += 1
    return "u"


def one_way_sites(receipt):
    """({site: outcomes seen} for one-way sites that need an exemption, beyond-domain sites).

    A beyond-domain site needs no exemption only when its in-domain outcomes and the outcomes only
    labelled cases reached are both outcomes together (verify.py's domain_label.completes). A site
    that only labelled cases reach, one way, still needs one (2026-12-19: KISS_Find_channel_end 0x10c,
    reached only by out-of-table stub-result cases)."""
    edges = receipt.get("conditional_branch_edges", {})
    beyond = set()
    for k, v in receipt.get("beyond_domain_sites", {}).items():
        if len(set(edges.get(k, [])) | set(v.get("outcomes", []))) == 2:
            beyond.add(int(k, 16))
    missing = {int(k, 16): {int(v, 16) for v in vs} for k, vs in edges.items()
               if len(vs) != 2 and int(k, 16) >= 0 and int(k, 16) not in beyond}
    return missing, beyond


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("archive", choices=sorted(RULES))
    p.add_argument("receipts", type=Path)
    p.add_argument("--apply", action="store_true")
    p.add_argument("--report", type=Path, help="write per-body classification here (JSON)")
    a = p.parse_args()
    rules = RULES[a.archive]
    verify = HERE / "verify.py"
    lines = verify.read_text().split("\n")
    names = {n for n, t in TARGETS.items() if archive_for(t[0], t[3])[0] == rules.archive}
    out, skipped = [], []
    totals = dict(removed=0, kept=0, a=0, c=0, n=0, x=0, u=0, b=0, entries_dropped=0)
    report = {}
    for line in lines:
        m = LINE.match(line)
        if not m or m.group(1) not in names:
            out.append(line)
            continue
        name = m.group(1)
        old = {int(x, 16) for x in m.group(2).replace(" ", "").split(",") if x}
        receipt = a.receipts / f"{name}.json"
        data = json.loads(receipt.read_text()) if receipt.is_file() else {}
        edges = data.get("conditional_branch_edges")
        if data.get("outcome") != "accepted" or not isinstance(edges, dict):
            skipped.append(name)
            out.append(line)
            continue
        # verify.py accepts a one-way site without an exemption when only beyond-domain cases
        # (domain_label.py) reached its other outcome; the receipt lists those sites, and they
        # need no exemption (2026-11-30: sc_add_bss 0x32, a NULL OSI-adapter slot, asserted here).
        missing, beyond = one_way_sites(data)
        totals["b"] += len(beyond)
        assert set(missing) <= old, (name, sorted(set(missing) - old))
        totals["removed"] += len(old) - len(missing)
        totals["kept"] += len(missing)
        if not missing:
            totals["entries_dropped"] += 1
            report[name] = dict(removed=len(old), kept={})
            continue
        insns = disassemble(rules.lib, TARGETS[name][0], name)
        kinds = {off: classify(rules, insns, off, seen) for off, seen in missing.items()}
        counts = {k: sum(v == k for v in kinds.values()) for k in "acnxu"}
        for k, c in counts.items():
            totals[k] += c
        report[name] = dict(removed=len(old) - len(missing), kept={hex(o): v for o, v in sorted(kinds.items())})
        sites = ", ".join(hex(x) for x in sorted(missing))
        notes = []
        if counts["a"]:
            notes.append(f"(a) assert/hang exit {', '.join(hex(o) for o in sorted(kinds) if kinds[o] == 'a')}")
        if counts["c"]:
            notes.append(f"(c) {counts['c']} NULL _log_write slot (ESP-IDF always sets it)")
        if counts["n"]:
            notes.append(f"{counts['n']} never executed")
        if counts["x"]:
            notes.append(f"(x) {counts['x']} in another function of the same section")
        if counts["u"]:
            how = f"{rules.search} search" if rules.search else "fixture cases (no case_search.py config)"
            notes.append(f"{counts['u']} one-way, not reached by {how}")
        out.append(f'        "{name}": {{{sites}}},  # {rules.label}: ' + "; ".join(notes))
    print(json.dumps(totals), "skipped (no accepted receipt):", len(skipped), skipped[:40])
    if a.report:
        a.report.write_text(json.dumps(dict(totals=totals, skipped=skipped, bodies=report), indent=1) + "\n")
    if a.apply:
        verify.write_text("\n".join(out))


if __name__ == "__main__":
    main()
