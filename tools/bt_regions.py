#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Compare a build's Bluetooth memory regions, and what BT memory release frees, with retail.

ESP-IDF's components/bt/controller/linker_rw_bt_controller.lf (the ESP32-C3 controller
fragment) surrounds the `.data*`, `.bss*` and COMMON input sections of two archives:

    libbt.a        -> _bt_data_*, _bt_bss_*, _bt_common_*
    libbtdm_app.a  -> _bt_controller_data_*, _bt_controller_bss_*, _bt_controller_common_*

The rule matches by archive name (`*libbtdm_app.a`), so in a flash-only controller build
(libbtdm_app_flash.a) the controller's data lands in the general .dram0.data/.dram0.bss and
the _bt_controller_* regions are empty. No code region exists: .iram1 and .text placement is
placement_audit.py's subject. `.sdata*`, `.sbss*` and `.dram1*` are not in any region.

esp_bt_controller_mem_release(ESP_BT_MODE_BLE) gives [_bt_controller_data] and
[_bt_controller_bss] to the heap (one area if adjacent), then the ROM's own btdm ranges;
esp_bt_mem_release(BLE) gives [_bt_bss]+[_bt_controller_bss] and [_bt_data]+[_bt_controller_data]
(each pair merged when adjacent), then the same ROM ranges. The ROM ranges are fixed by the
ROM and are the same in every image. Neither frees the COMMON regions (bt.c, esp32c3).

For BUILD this script reports:
  regions    each region's bounds and size, and the input sections inside it;
  released   the ranges each release call frees, and what lies in them;
  owners     every input section inside a freed controller range must be controller data
             (retail libbtdm_app*.a, or one of our C files that replaces it); inside a freed
             libbt range, libbt.a or controller data. Anything else would be freed while in use.
With --retail RETAIL_BUILD it also compares, for every retail controller data object (each
named data symbol of a libbtdm_app*.a input section), the region it occupies in retail with
the region of the same name in BUILD. A difference fails.

    python3 -B tools/bt_regions.py BUILD [--retail RETAIL_BUILD] [--json OUT]
"""
import argparse
import collections
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import data_verify as dv  # noqa: E402

REGIONS = dv.BT_REGIONS
CONTROLLER = re.compile(r"lib(btdm_app|btdm_app_flash)\.a\(")
LIBBT = re.compile(r"/libbt\.a\(")


def controller_sources(ledger=dv.LEDGER):
    """Repo-relative C sources that replace retail controller code or data (stems)."""
    led = json.loads(Path(ledger).read_text())
    stems = set()
    for key, e in list(led["entries"].items()) + list(led.get("data_entries", {}).items()):
        if Path(e.get("archive", "")).name in ("libbtdm_app.a", "libbtdm_app_flash.a"):
            src = e.get("source") or f"targets/esp32c3/baseline/main/rate_helpers/{key.split('::')[-1]}.c"
            stems.add(Path(src).name)
    return stems


def object_name(source):
    m = re.search(r"\(([^()]+)\)$", source)
    return m[1] if m else Path(source).name


def classify(source, ours_controller):
    """controller | libbt | other, for one map input object."""
    if CONTROLLER.search(source):
        return "controller"
    if LIBBT.search(source) or source.endswith("/libbt.a"):
        return "libbt"
    if "libmain.a(" in source or "libbtdm_app_c3.a(" in source:
        name = object_name(source)
        stem = name[:-4] if name.endswith(".obj") else name
        if stem in ours_controller or stem.startswith(("btdm_data_", "btdm_flash_data_")):
            return "controller"
    return "other"


# Writable input sections: the region rules take .data* and .bss* (and COMMON); .sdata*, .sbss*
# and .dram1* go to the general sections in every build. Rodata has no region.
WRITABLE = (".data", ".bss", "COMMON", ".sdata", ".sbss", ".dram1")


def our_names(image, sym, member):
    """Names our C may give a retail object: the same name; a retail static `x.N` renamed by
    the archive edit to `wNN_<member>_x_N` or `wNN_<member>_x` (waves 56/57/59; the member
    stem may be cut at its first `_`, as rwip_driver.o -> w56_rwip_enc_in_buf); or the base name."""
    yield sym
    if "." in sym:
        stem = member.rsplit(".", 1)[0]
        base = sym.split(".")[0]
        flats = {f"_{s}_{x}" for s in (stem, stem.split("_")[0]) for x in (sym.replace(".", "_"), base)}
        for name in sorted(n for n in image.by_name
                           if n.startswith("w") and any(re.fullmatch(r"w\d+" + re.escape(f), n) for f in flats)):
            yield name
        yield sym.split(".")[0]


def regions(image):
    out = {}
    for name in REGIONS:
        s, e = image.symbol(f"_{name}_start"), image.symbol(f"_{name}_end")
        if s is not None and e is not None:
            out[name] = (s["st_value"], e["st_value"])
    return out


def region_of(bounds, address):
    for name, (s, e) in bounds.items():
        if s <= address < e:
            return name
    return None


def merge(a, b):
    """esp_bt_mem_release_areas(): one range if a ends where b starts, else both."""
    if a[1] == b[0]:
        return [(a[0], b[1])]
    return [r for r in (a, b) if r[0] != r[1]]


def released(bounds):
    def get(n):
        return bounds.get(n, (0, 0))
    return {
        "esp_bt_controller_mem_release": merge(get("bt_controller_data"), get("bt_controller_bss")),
        "esp_bt_mem_release": merge(get("bt_bss"), get("bt_controller_bss"))
        + merge(get("bt_data"), get("bt_controller_data")),
    }


def data_symbols(image, start, end):
    names = []
    for name, syms in image.by_name.items():
        for s in syms:
            if s["st_info"]["type"] in ("STT_OBJECT", "STT_NOTYPE") and s["st_shndx"] != "SHN_ABS" \
                    and start <= s["st_value"] < end and not name.startswith(("$", ".L")):
                names.append((name, s["st_info"]["bind"] == "STB_LOCAL"))
    return sorted(set(names))


def inputs_in(image, start, end):
    return [i for i in image.inputs if i[0] < end and i[1] > start]


def report(build, retail=None, name="c3_diagnostic", ledger=dv.LEDGER):
    image = dv.Image(build, name)
    ours_controller = controller_sources(ledger)
    bounds = regions(image)
    out = {"build": str(build), "regions": {}, "released": {}, "problems": []}
    for r, (s, e) in bounds.items():
        contents = collections.Counter()
        for start, end, section, source in inputs_in(image, s, e):
            contents[classify(source, ours_controller)] += end - start
        out["regions"][r] = {"start": s, "end": e, "size": e - s, "contents": dict(contents)}
    for call, ranges in released(bounds).items():
        rows = []
        for s, e in ranges:
            for start, end, section, source in inputs_in(image, s, e):
                owner = classify(source, ours_controller)
                region = region_of(bounds, start)
                allowed = {"controller"} if region and "controller" in region else {"controller", "libbt"}
                if owner not in allowed:
                    out["problems"].append(f"{call}: {section} of {source.split('/')[-1]} ({owner}) at "
                                           f"{start:#x} would be freed while in use")
                rows.append({"section": section, "object": source.split("/")[-1], "owner": owner,
                             "size": end - start})
        out["released"][call] = {"ranges": [[s, e] for s, e in ranges], "bytes": sum(e - s for s, e in ranges),
                                 "inputs": rows}
    image_close = [image]
    if retail is not None:
        rimage = dv.Image(retail, name)
        image_close.append(rimage)
        rbounds = regions(rimage)
        out["retail_regions"] = {r: {"start": s, "end": e, "size": e - s} for r, (s, e) in rbounds.items()}
        objects = []
        for start, end, section, source in rimage.inputs:
            if not CONTROLLER.search(source) or not section.startswith(WRITABLE):
                continue
            rregion = region_of(rbounds, start)
            syms = data_symbols(rimage, start, end)
            if not syms:
                objects.append({"section": section, "member": object_name(source), "symbol": None,
                                "retail_region": rregion, "region": None, "verdict": "unnamed"})
                continue
            for sym, local in syms:
                row = {"section": section, "member": object_name(source), "symbol": sym,
                       "retail_region": rregion}
                hits = []
                for candidate in our_names(image, sym, object_name(source)):
                    hits = [h for h in image.by_name.get(candidate, ())
                            if h["st_info"]["type"] in ("STT_OBJECT", "STT_NOTYPE")]
                    if hits:
                        if candidate != sym:
                            row["our_symbol"] = candidate
                        break
                if not hits:
                    row.update(region=None, verdict="unlinked")
                elif all(h["st_shndx"] == "SHN_ABS" for h in hits):
                    row.update(region=None, verdict="rom")
                else:
                    globals_ = [h for h in hits if h["st_info"]["bind"] != "STB_LOCAL"] or hits
                    regs = {region_of(bounds, h["st_value"]) for h in globals_}
                    row["region"] = sorted(regs, key=str)[0] if len(regs) == 1 else sorted(regs, key=str)
                    row["verdict"] = "same" if regs == {rregion} else "moved"
                    if row["verdict"] == "moved":
                        out["problems"].append(f"{sym} ({row['member']} {section}): retail region "
                                               f"{rregion}, ours {row['region']}")
                objects.append(row)
        out["objects"] = objects
        counts = collections.Counter((o["retail_region"] or "general", o["verdict"]) for o in objects)
        out["object_counts"] = {f"{r}/{v}": n for (r, v), n in sorted(counts.items())}
    for i in image_close:
        i.close()
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path)
    parser.add_argument("--retail", type=Path)
    parser.add_argument("--name", default="c3_diagnostic")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    out = report(args.build, args.retail, args.name)
    print(f"bt-regions {args.build}")
    for r, info in out["regions"].items():
        rr = out.get("retail_regions", {}).get(r)
        tail = f"   retail {rr['size']:6}" if rr else ""
        print(f"  {r:22} {info['start']:#010x}-{info['end']:#010x} {info['size']:6} B {info['contents']}{tail}")
    for call, info in out["released"].items():
        print(f"  {call}: {info['bytes']} B in {len(info['ranges'])} range(s)"
              + "".join(f" [{s:#x},{e:#x})" for s, e in info["ranges"]))
    if "object_counts" in out:
        print(f"  retail controller objects (retail region/verdict): {out['object_counts']}")
    for p in out["problems"]:
        print(f"  FAIL {p}")
    print(f"bt-regions {args.build}: {'FAIL' if out['problems'] else 'PASS'} ({len(out['problems'])} problem(s))")
    if args.json:
        args.json.write_text(json.dumps(out, indent=2) + "\n")
    return 1 if out["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
