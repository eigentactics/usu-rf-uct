# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Anchor-aware reference graph and root reachability for libbtdm_app.a (ESP32-C3 BT desk pass).

usage: btreach.py ROOTS_JSON OUT_JSON      (needs IDF_PATH and riscv32-esp-elf-readelf/ar on PATH)

Graph. Every relocation in every section of the pinned C3 archives (libbtdm_app_flash.a excluded:
components/bt/controller/CMakeLists.txt links either it or libbtdm_app.a, never both) is an edge from
the sized FUNC/OBJECT symbol whose range holds the relocation offset to the symbol it names. A
relocation naming a section symbol, a .LANCHORn or another local label is resolved by address
(value + addend) to the sized symbol covering it in that section, as refscan.py does; a global name
resolves to its definition, preferring libbtdm_app.a, and a local (static) FUNC/OBJECT name to the
symbol in the same object. Self references and R_RISCV_RELAX/ALIGN and
pcrel_lo12 relocations (which name the auipc label, not a target) are dropped.

Roots (ROOTS_JSON). {"live": {symbol: why}, "gated": {symbol: "Kconfig gate"}, "stub": {symbol: ld}}:
  live   symbols the default BT configuration references from ESP-IDF source, plus every libbtdm_app
         symbol referenced from another pinned archive (added automatically, conservative);
  gated  symbols referenced only from ESP-IDF source behind a non-default Kconfig option;
  stub   names a default-configuration ROM linker script binds to 0: edges into them are cut in the
         live closure (the reference resolves to address 0, not to the archive body).

Output: per libbtdm_app function or object, whether the live closure reaches it, whether the live+gated closure
reaches it (and through which gated roots), and its in-edges with their sources. A body outside both
closures has no route from anything a C3 image runs."""
import collections, json, os, re, subprocess, sys, tempfile
from pathlib import Path

BTDM = "bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"
OTHERS = ["esp_wifi/lib/esp32c3/" + a for a in ("libcore.a", "libespnow.a", "libmesh.a", "libnet80211.a",
                                                "libpp.a", "libsmartconfig.a", "libwapi.a")] + \
         ["esp_phy/lib/esp32c3/libphy.a", "esp_phy/lib/esp32c3/libbtbb.a", "esp_coex/lib/esp32c3/libcoexist.a",
          "esp_phy/lib/esp32c3/libbttestmode.a", "esp_phy/lib/esp32c3/librftest.a",
          "openthread/lib/esp32c3/libopenthread_br.a"]
SKIP_TYPES = {"R_RISCV_RELAX", "R_RISCV_ALIGN", "R_RISCV_PCREL_LO12_I", "R_RISCV_PCREL_LO12_S"}


def run(*cmd, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, check=True).stdout


def parse(obj):
    secs = {}
    for l in run("riscv32-esp-elf-readelf", "-SW", str(obj)).splitlines():
        m = re.match(r"\s*\[\s*(\d+)\]\s+(\S+)", l)
        if m:
            secs[m.group(1)] = m.group(2)
    syms = []
    for l in run("riscv32-esp-elf-readelf", "-sW", str(obj)).splitlines():
        f = l.split()
        if len(f) >= 7 and f[0].rstrip(":").isdigit():
            syms.append({"value": int(f[1], 16), "size": int(f[2], 0), "type": f[3], "bind": f[4],
                         "ndx": f[6], "name": f[7] if len(f) > 7 else ""})
    rels = []
    sec = None
    for l in run("riscv32-esp-elf-readelf", "-rW", str(obj)).splitlines():
        m = re.match(r"Relocation section '\.rela([^']+)'", l)
        if m:
            sec = m.group(1)
            continue
        f = l.split()
        if len(f) >= 5 and re.fullmatch(r"[0-9a-f]{8}", f[0]):
            a = re.search(r"([+-])\s*([0-9a-f]+)\s*$", " ".join(f[5:]))
            add = 0 if not a else int(a.group(2), 16) * (1 if a.group(1) == "+" else -1)
            rels.append((sec, int(f[0], 16), f[2], f[4], add))
    return secs, syms, rels


def main():
    roots_cfg = json.loads(Path(sys.argv[1]).read_text())
    # "archive" in ROOTS_JSON selects the controller archive under study (default libbtdm_app.a); the
    # other controller archive is never linked with it, so it is left out of the graph
    target_rel = roots_cfg.get("archive", BTDM)
    target = Path(target_rel).name
    idf = Path(os.environ["IDF_PATH"]) / "components"
    nodes = {}                     # node id -> {"archive", "member", "section", "type"}
    globals_ = {}                  # global name -> node id (libbtdm_app preferred)
    pending = []                   # (src node, kind, payload)
    with tempfile.TemporaryDirectory() as td:
        for rel in [target_rel] + OTHERS:
            arch = idf / rel
            if not arch.exists():
                continue
            an = Path(rel).name
            sub = Path(td) / an
            sub.mkdir()
            run("riscv32-esp-elf-ar", "x", str(arch), cwd=sub)
            for obj in sorted(sub.glob("*.o")):
                secs, syms, rels = parse(obj)
                sized = collections.defaultdict(list)       # section index -> [(lo, hi, node)]
                anchors = {}                                 # local name/section -> (ndx, value)
                local_nodes = {}                             # local FUNC/OBJECT name -> node id
                for s in syms:
                    if s["ndx"] in ("UND", "ABS", "COM") or not s["ndx"].isdigit():
                        continue
                    if s["type"] in ("FUNC", "OBJECT") and s["name"]:
                        nid = s["name"] if an == target and s["bind"] != "LOCAL" else \
                            f"{an}:{obj.name}:{s['name']}"
                        if s["bind"] == "LOCAL" and an == target:
                            nid = f"{obj.name}:{s['name']}"
                        nodes.setdefault(nid, {"archive": an, "member": obj.name, "section": secs.get(s["ndx"], ""),
                                               "type": s["type"], "bind": s["bind"]})
                        sized[s["ndx"]].append((s["value"], s["value"] + max(s["size"], 1), nid))
                        if s["bind"] == "LOCAL":
                            local_nodes[s["name"]] = nid
                        if s["bind"] != "LOCAL" and (an == target or s["name"] not in globals_):
                            globals_[s["name"]] = nid
                    if s["bind"] == "LOCAL" and s["type"] in ("SECTION", "NOTYPE"):
                        anchors[s["name"] or secs.get(s["ndx"], "")] = (s["ndx"], s["value"])
                for ndx, name in secs.items():
                    anchors.setdefault(name, (ndx, 0))
                secidx = {v: k for k, v in secs.items()}

                def cover(ndx, addr):
                    for lo, hi, nid in sized.get(ndx, ()):
                        if lo <= addr < hi:
                            return nid
                    return None

                for sec, off, rtype, sym, add in rels:
                    if rtype in SKIP_TYPES:
                        continue
                    src = cover(secidx.get(sec), off) or f"{an}:{obj.name}:{sec}"
                    if sym in local_nodes:             # a static function or object named directly
                        pending.append((src, "node", local_nodes[sym]))
                    elif sym in anchors:
                        ndx, val = anchors[sym]
                        # an address no sized symbol covers (a jump table or other unnamed data) stays a node
                        # of its own, named after its section, so edges out of it are not lost
                        tgt = cover(ndx, val + add) or f"{an}:{obj.name}:{secs.get(ndx, ndx)}"
                        pending.append((src, "node", tgt))
                    else:
                        pending.append((src, "name", sym))
    edges = collections.defaultdict(set)
    for src, kind, val in pending:
        tgt = val if kind == "node" else globals_.get(val)
        if tgt and tgt != src:
            edges[src].add(tgt)
    nodes_in = collections.defaultdict(set)
    for s, ts in edges.items():
        for t in ts:
            nodes_in[t].add(s)

    stub = set(roots_cfg.get("stub", {}))
    live_roots = set(roots_cfg["live"])
    auto = set()                   # libbtdm_app symbols referenced from another pinned archive
    for s, ts in edges.items():
        src_archive = nodes[s]["archive"] if s in nodes else s.split(":")[0]
        if src_archive != target:
            auto |= {t for t in ts if nodes.get(t, {}).get("archive") == target}

    def closure(roots, cut):
        seen, todo = set(), [globals_.get(r, r) for r in roots if r in nodes or r in globals_]
        while todo:
            n = todo.pop()
            if n in seen or n in cut:
                continue
            seen.add(n)
            todo.extend(edges.get(n, ()))
        return seen

    live = closure(live_roots | auto, stub)
    per_gate = {g: closure({g}, set()) for g in roots_cfg.get("gated", {})}
    per_stub = {g: closure({g}, set()) for g in stub}
    full = closure(live_roots | auto | set(roots_cfg.get("gated", {})) | stub, set())
    out = {"note": __doc__.split("\n\n")[0], "roots": roots_cfg, "auto_live_from_other_archives": sorted(auto),
           "bodies": {}}
    for nid, info in sorted(nodes.items()):
        if info["archive"] != target:
            continue
        out["bodies"][nid] = {
            "member": info["member"], "section": info["section"], "type": info["type"],
            "live": nid in live, "any_config": nid in full,
            "via_gated": sorted(g for g, c in per_gate.items() if nid in c),
            "via_stub": sorted(g for g, c in per_stub.items() if nid in c),
            "in_edges": sorted(nodes_in.get(nid, ())),
            "in_edge_sections": sorted({nodes[x]["member"] + ":" + nodes[x]["section"] if x in nodes else x
                                        for x in nodes_in.get(nid, ())}),
        }
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    b = out["bodies"]
    print(f"btreach: {len(b)} libbtdm_app symbols; live {sum(v['live'] for v in b.values())}; "
          f"any config {sum(v['any_config'] for v in b.values())}; auto-live from other archives {len(auto)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
