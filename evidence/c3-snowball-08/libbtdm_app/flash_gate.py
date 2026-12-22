# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Archive-level disabled-by-esp-idf proposal for libbtdm_app_flash.a (sha256 7b17f76f...).

usage: flash_gate.py IDF_PATH HELD_JSON PERBODY_JSON OUT_JSON [--sdkconfig FILE] [--map MAP] [--map-flash MAP]

1. Checks the gate in the pinned ESP-IDF sources and fails closed when any fact differs:
   - components/bt/controller/CMakeLists.txt: for the C3 it links lib${lib_name}.a with lib_name
     "btdm_app_flash" only under CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY, otherwise "btdm_app" (never both);
   - BT_CTRL_RUN_IN_FLASH_ONLY is "default n" (controller/esp32c3/Kconfig.in) and every
     "select BT_CTRL_RUN_IN_FLASH_ONLY" in components/ comes from BT_CTRL_LE_LOG_EN;
   - BT_CTRL_LE_LOG_EN is "default y if BLE_LOG_LL_ENABLED" / "default n", and is selected only by
     BT_LOG_CRITICAL_ONLY_CTRL, which sits inside "if BT_LOG_CRITICAL_ONLY" (menuconfig, default n);
   - BLE_LOG_LL_ENABLED sits inside "if BLE_LOG_ENABLED" (default n).
2. Optional generated evidence (from flash-gate-app/, see README): --sdkconfig must be the default
   sdkconfig with CONFIG_BT_ENABLED=y and must leave CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY unset; --map (that
   build) must load libbtdm_app.a and no libbtdm_app_flash.a member; --map-flash (positive control,
   CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY=y) must load libbtdm_app_flash.a members and no libbtdm_app.a member.
3. Writes the proposal: every outstanding (non-whole) ledger entry of the archive that the coordinator's
   HELD_JSON does not hold gets disabled-by-esp-idf with the gate cited (the libwapi/libble_mesh
   archive-level precedent, coordinator 2026-12-21). PERBODY_JSON (the dispositions file desk1.py writes
   for the flash roots, run on the same held list) is kept per body as "flash_only_config": whether the flash-only configuration reaches it.
   Held entries are counted only; their names stay out of the output."""
import collections, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = "libbtdm_app_flash.a"
SHA = "7b17f76f7e63554ecc4cbb72cc94e1203a80804bebf68461a888817d28ce6ecf"
GATE = ("CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY (default n, components/bt/controller/esp32c3/Kconfig.in): "
        "components/bt/controller/CMakeLists.txt register_bt_ctrl_libs() links libbtdm_app_flash.a instead of "
        "libbtdm_app.a only with it. Its only selector is CONFIG_BT_CTRL_LE_LOG_EN (default n; default y only "
        "with CONFIG_BLE_LOG_LL_ENABLED, inside CONFIG_BLE_LOG_ENABLED, default n; selected only by "
        "CONFIG_BT_LOG_CRITICAL_ONLY_CTRL, inside CONFIG_BT_LOG_CRITICAL_ONLY, default n)")


def fail(msg):
    sys.exit(f"flash_gate: gate check failed: {msg}")


def strip_help(text):
    """Drop Kconfig help text (the lines after "help" indented deeper than it), so prose can't match."""
    out, help_indent = [], None
    for line in text.splitlines():
        indent = len(line) - len(line.lstrip())
        if help_indent is not None:
            if not line.strip() or indent > help_indent:
                continue
            help_indent = None
        if line.strip() == "help":
            help_indent = indent
            continue
        out.append(line)
    return out


def blocks(text):
    """Map each config/menuconfig name to its body text (up to the next config/menuconfig/if/endif/menu)."""
    out, cur, buf = {}, None, []
    for line in strip_help(text):
        m = re.match(r"\s*(menu)?config\s+(\w+)", line)
        if m or re.match(r"\s*(if|endif|menu|endmenu|choice|endchoice|source)\b", line):
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = (m.group(2) if m else None), []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def enclosing_ifs(text, name):
    stack = []
    for line in strip_help(text):
        if m := re.match(r"\s*if\s+(.+?)\s*(#.*)?$", line):
            stack.append(m.group(1))
        elif re.match(r"\s*endif\b", line):
            stack.pop()
        elif re.match(rf"\s*(menu)?config\s+{name}\s*$", line):
            return list(stack)
    fail(f"{name} not found")


def kconfigs(comp):
    return sorted(p for p in comp.rglob("Kconfig*") if p.is_file())


def check_idf(idf):
    comp = idf / "components"
    cm = (comp / "bt/controller/CMakeLists.txt").read_text()
    c3 = re.search(r"if\(CONFIG_IDF_TARGET_ESP32C3\)(.*?)elseif\(", cm, re.S)
    want = (r'if\(CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY\)\s*set\(lib_name "btdm_app_flash"\)\s*else\(\)\s*'
            r'set\(lib_name "btdm_app"\)\s*endif\(\)\s*add_prebuilt_library\(bt_btdm_app\s*'
            r'"\$\{CMAKE_CURRENT_FUNCTION_LIST_DIR\}/lib_esp32c3_family/esp32c3/lib\$\{lib_name\}\.a"\)')
    if not c3 or not re.search(want, c3.group(1)) or c3.group(1).count("add_prebuilt_library") != 1:
        fail("C3 branch of components/bt/controller/CMakeLists.txt changed")
    if sum(p.read_text(errors="replace").count("btdm_app_flash") for p in comp.rglob("CMakeLists.txt") if p.is_file()) != 2:
        fail("another CMakeLists.txt names btdm_app_flash")  # the C3 and S3 branches of the file above
    kc = (comp / "bt/controller/esp32c3/Kconfig.in").read_text()
    kb = blocks(kc)
    if not re.search(r"^\s*default n\s*$", kb.get("BT_CTRL_RUN_IN_FLASH_ONLY", ""), re.M) or \
            "default y" in kb["BT_CTRL_RUN_IN_FLASH_ONLY"]:
        fail("BT_CTRL_RUN_IN_FLASH_ONLY default is not n")
    sel_flash, sel_log = [], []
    for p in kconfigs(comp):
        text = p.read_text(errors="replace")
        for name, body in blocks(text).items():
            if re.search(r"select\s+BT_CTRL_RUN_IN_FLASH_ONLY\b", body):
                sel_flash.append((str(p.relative_to(idf)), name))
            if re.search(r"select\s+BT_CTRL_LE_LOG_EN\b", body):
                sel_log.append((str(p.relative_to(idf)), name))
    if sel_flash != [("components/bt/controller/esp32c3/Kconfig.in", "BT_CTRL_LE_LOG_EN")]:
        fail(f"selectors of BT_CTRL_RUN_IN_FLASH_ONLY: {sel_flash}")
    log = kb["BT_CTRL_LE_LOG_EN"]
    if sorted(re.findall(r"^\s*(default .*?)\s*$", log, re.M)) != ["default n", "default y if BLE_LOG_LL_ENABLED"]:
        fail("BT_CTRL_LE_LOG_EN defaults changed")
    if sel_log != [("components/bt/common/Kconfig.in", "BT_LOG_CRITICAL_ONLY_CTRL")]:
        fail(f"selectors of BT_CTRL_LE_LOG_EN: {sel_log}")
    common = (comp / "bt/common/Kconfig.in").read_text()
    if "BT_LOG_CRITICAL_ONLY" not in enclosing_ifs(common, "BT_LOG_CRITICAL_ONLY_CTRL"):
        fail("BT_LOG_CRITICAL_ONLY_CTRL is no longer inside if BT_LOG_CRITICAL_ONLY")
    cb = blocks(common)["BT_LOG_CRITICAL_ONLY"]
    if not re.search(r"^\s*default n\s*$", cb, re.M) or "default y" in cb:
        fail("BT_LOG_CRITICAL_ONLY default is not n")
    bl = (comp / "bt/common/ble_log/Kconfig.in").read_text()
    if "BLE_LOG_ENABLED" not in enclosing_ifs(bl, "BLE_LOG_LL_ENABLED"):
        fail("BLE_LOG_LL_ENABLED is no longer inside if BLE_LOG_ENABLED")
    bb = blocks(bl)["BLE_LOG_ENABLED"]
    if not re.search(r"^\s*default n\s*$", bb, re.M) or "default y" in bb:
        fail("BLE_LOG_ENABLED default is not n")
    selectors = [(str(p.relative_to(idf)), n) for p in kconfigs(comp)
                 for n, b in blocks(p.read_text(errors="replace")).items()
                 if re.search(r"select\s+(BLE_LOG_ENABLED|BT_LOG_CRITICAL_ONLY)\b", b)]
    # BLE_LOG_ENABLED is selected only from inside BT_LOG_CRITICAL_ONLY (default n); nothing selects that
    for path, name in selectors:
        if path != "components/bt/common/Kconfig.in" or \
                "BT_LOG_CRITICAL_ONLY" not in enclosing_ifs(common, name) + [name]:
            fail(f"unexpected selector {name} in {path}")
    return {"cmake": "components/bt/controller/CMakeLists.txt (C3 branch of register_bt_ctrl_libs)",
            "selectors_of_flash_only": [n for _, n in sel_flash], "selectors_of_le_log_en": [n for _, n in sel_log],
            "selectors_of_ble_log_enabled_or_critical_only": sorted(n for _, n in selectors)}


def check_generated(args):
    seen = {}
    if "--sdkconfig" in args:
        text = Path(args[args.index("--sdkconfig") + 1]).read_text()
        if "CONFIG_BT_ENABLED=y" not in text.splitlines() or \
                "# CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY is not set" not in text.splitlines():
            fail("generated sdkconfig does not show BT enabled with RUN_IN_FLASH_ONLY unset")
        seen["sdkconfig"] = "CONFIG_BT_ENABLED=y; # CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY is not set"
    for flag, linked, absent in (("--map", "libbtdm_app.a(", "libbtdm_app_flash.a("),
                                 ("--map-flash", "libbtdm_app_flash.a(", "libbtdm_app.a(")):
        if flag in args:
            text = Path(args[args.index(flag) + 1]).read_text(errors="replace")
            n_in, n_out = text.count(linked), text.count(absent)
            if n_in == 0 or n_out != 0:
                fail(f"{flag}: {linked} {n_in} lines, {absent} {n_out} lines")
            seen[flag[2:]] = {linked.rstrip("("): n_in, absent.rstrip("("): 0}
    return seen


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    idf, held_p, perbody_p, out_p = (Path(a) for a in sys.argv[1:5])
    facts = check_idf(idf)
    generated = check_generated(sys.argv[5:])
    held = json.loads(held_p.read_text())
    perbody = json.loads(perbody_p.read_text())["bodies"]
    entries = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    bodies, counts = {}, collections.Counter()
    for key, e in sorted(entries.items()):
        if e.get("archive") != ARCHIVE:
            continue
        if e.get("archive_sha256") != SHA:
            fail(f"{key}: archive_sha256 differs")
        if e["coverage"] == "whole":
            counts["whole (kept)"] += 1
            continue
        name = key.split("::", 1)[1]
        if e["member"] in held["members"] or name in held["bodies"] or any(s in name for s in held["substrings"]):
            counts["held"] += 1
            continue
        if key not in perbody:
            fail(f"{key}: missing from the per-body flash-only pass")
        row = perbody[key]
        if row["disposition"] not in ("disabled-by-esp-idf", "no-c3-caller"):
            fail(f"{key}: unexpected per-body disposition {row['disposition']}")
        reached = row["disposition"] == "disabled-by-esp-idf"
        counts["disabled-by-esp-idf"] += 1
        counts["flash-only: reached" if reached else "flash-only: no caller"] += 1
        bodies[key] = {"member": e["member"], "disposition": "disabled-by-esp-idf", "gate": "archive",
                       "flash_only_config": "reached" if reached else "no caller even in the flash-only configuration"}
        if reached:
            bodies[key]["flash_only_roots"] = row["gates"]
        else:
            bodies[key]["flash_only_reason"] = row["reason"]
    if len(bodies) != len(perbody):
        fail(f"{len(perbody)} per-body rows, {len(bodies)} outstanding non-held entries")
    out = {"schema": "c3-snowball-dispositions/1 (proposal; the coordinator decides how the ledger records it)",
           "archive": ARCHIVE, "archive_fields": [ARCHIVE], "archive_sha256": SHA,
           "desk": "btflash-desk (archive gate over bt-desk-1's per-body pass)", "date": "2026-12-21",
           "ruling": "coordinator 2026-12-21 (COORDINATOR-NOTES, btflash-desk): libbtdm_app_flash.a takes archive-level disabled-by-esp-idf (CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY, default n, checked by flash_gate.py), replacing the per-body proposals; flash_only_config keeps the per-body split as a record; the BT held list applies (bt-desk-1 second pass)",
           "domain": ("BT domain (coordinator 2026-12-21): ESP-IDF v6.1.1's default sdkconfig plus "
                      "CONFIG_BT_ENABLED=y, every other option at its default; HCI through esp_vhci_host_send_packet"),
           "gate": GATE, "gate_checks": facts, "generated_evidence": generated,
           "dispositions": {"disabled-by-esp-idf": "archive level: the archive is linked only under a non-default "
                            "Kconfig option, so no default-configuration image contains the body (the libwapi and "
                            "libble_mesh precedent)"},
           "flash_only_config": ("bt-desk-1's per-body pass (btreach.py from bt-flash-roots.json, desk1.py), kept for "
                                 "the record: 'reached' (with the gated ESP-IDF roots, flash_only_roots) when the "
                                 "flash-only configuration reaches the body, otherwise no caller even there "
                                 "(flash_only_reason)"),
           "counts": dict(sorted(counts.items())),
           "held": {"count": counts["held"], "note": "held (private); see coordinator"},
           "bodies": bodies}
    out_p.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(dict(sorted(counts.items())), file=sys.stderr)


if __name__ == "__main__":
    main()
