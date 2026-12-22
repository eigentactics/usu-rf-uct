# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Classify every libbtdm_app.a (or, with a flash roots file, libbtdm_app_flash.a) ledger entry with
coverage != whole from btreach.py's output. The archive is the one REACH_JSON's roots name.

usage: desk1.py REACH_JSON HELD_JSON OUT_DESK_JSON OUT_DISPOSITIONS_JSON ROMREFS_JSON

Both archive spellings in the ledger count ("libbtdm_app.a" and
"components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"; same archive_sha256, disjoint keys).
Verdicts:
  held                 HELD_JSON (the coordinator's, untracked) names the member, body or name fragment
  no-c3-caller         outside the live and the any-configuration closures (proposal)
  rom-equiv-debt       outside both closures but ROM-bound: no C caller even under C3_ROM_OVERRIDE, while
                       romrefs.py finds mask-ROM code or data that reaches the ROM copy (2026-12-18 ruling: open
                       ROM-equivalence debt). With no ROM reference in rev0/rev3/rev101 either, the body is
                       no-c3-caller (the libpp wDev_IndicateAmpdu precedent, coordinator 2026-12-19).
  disabled-by-esp-idf  inside the any-configuration closure only, through a gated root or a default
                       ROM linker-script stub (proposal; the gate is cited)
  rom-bound            live, retail binds the name to mask ROM: in domain with the C3_ROM_OVERRIDE caller set
                       (2026-12-18 ruling); a ROM-override board proposal
  board                live flash body: a board proposal, with the route derived from its name and member
  open-static          live, but the retail body is a static symbol that its own object's table reaches, while
                       the ledger C defines the global name, which a default ROM script binds to 0: the C cannot
                       stand in for the retail body until that whole object is reconstructed"""
import collections, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ROUTES = [  # (regex on name, member set or None, route)
    (r"test|dtm", None, "DTM: HCI LE transmitter/receiver test commands over VHCI (CONFIG_BT_CTRL_DTM_ENABLE default y)"),
    (r"^(f_)?hci_vendor|^hci_unknown", None, "vendor-specific or unknown HCI command over VHCI (esp_vhci_host_send_packet, esp_bt.h)"),
    (r"^(f_)?hci_.*(per_adv|ext_adv|adv_set|adv_sets|ext_scan_rsp)", None, "extended/periodic advertising HCI commands over VHCI (BLE 5.0 features default y with the default host)"),
    (r"^(f_)?hci_.*(enc|ltk|p256|dhkey)", None, "HCI LE security commands over VHCI; peer encryption needs a connected peer"),
    (r"^(f_)?hci_.*create_con", None, "central role: HCI LE (extended) create connection to the C3 peer"),
    (r"^(f_)?hci_", None, "HCI command over VHCI (esp_vhci_host_send_packet, esp_bt.h)"),
    (r"^(f_)?ll_|^(f_)?llc_|llcp", None, "LLCP PDU or procedure on a connection with the C3 peer (peer actions in domain)"),
    (r"enc|ping|auth_payl", None, "encrypted connection with the C3 peer (pairing, LE ping)"),
    (r"adv", None, "advertising (legacy/extended/periodic) set up through HCI"),
    (r"con|init", {"lld_con.o", "llc_con_upd.o", "lld_init.o", "llm_init.o", "llc_chmap_upd.o", "llc_phy_upd.o"},
     "connection events with the C3 peer"),
    (r"btdm_controller|sleep|wakeup|power|deinit|disable|txpwr", None,
     "public controller APIs (esp_bt_controller_init/enable/disable/deinit, esp_ble_tx_power_set/get, sleep)"),
]


MEMBER_ROUTES = [  # fallback by member prefix
    (("llc", "aes", "lld_con", "lld_init", "llm_init"), "connection with the C3 peer (central or peripheral), "
     "with pairing where the member is aes*/llc_encrypt"),
    (("lld_adv", "llm_adv", "lld_per_adv"), "advertising (legacy/extended/periodic) set up through HCI"),
    (("lld_test", "bt_rw_v9"), "DTM: HCI LE test commands over VHCI (CONFIG_BT_CTRL_DTM_ENABLE default y)"),
    (("llm", "hci", "vhci", "h4tl", "vshci"), "HCI command or event traffic over VHCI (esp_vhci_host_send_packet, esp_bt.h)"),
    (("lld", "rwip", "rwble", "sch_", "ke_", "co_", "intc", "emi", "task", "misc", "arch_main", "btdm_log",
      "sdk_config", "rf_", "ble_util", "led", "eif", "nvds", "flash", "coex_schm", "hl_itf", "dbg"),
     "controller core: init/enable/disable/deinit through the public esp_bt_controller_* APIs and the scheduler, "
     "radio and sleep paths any BLE activity drives"),
]


def route(name, member):
    for rx, members, text in ROUTES:
        if re.search(rx, name) and (members is None or member in members):
            return text
    for prefixes, text in MEMBER_ROUTES:
        if member.startswith(prefixes):
            return text
    return "open: no route derived at the desk"


HEADER = {
    "schema": "c3-snowball-dispositions/1 (proposal; the coordinator decides how the ledger records it)",
    "archive": "libbtdm_app.a",
    "archive_fields": ["libbtdm_app.a", "components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a"],
    "archive_sha256": "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7",
    "desk": "bt-desk-1",
    "date": "2026-12-21",
    "ruling": "coordinator 2026-12-21 (COORDINATOR-NOTES 'rulings: BT controller domain (bt-desk-1)'): the BT domain is ESP-IDF's default sdkconfig plus CONFIG_BT_ENABLED=y with HCI through esp_vhci_host_send_packet in domain; bodies reached only through functions headers tell apps not to call, or exported but undeclared, are no-c3-caller; ROM-bound bodies with no flash referrer and unreachable ROM copies are no-c3-caller; held BT bodies are tracked by count only. Second pass: llm_rpa_renew_to_handler open-static accepted; libbtdm_app_flash.a takes the same held list",
    "domain": ("BT desk domain (coordinator ruling 2026-12-21): ESP-IDF v6.1.1's default sdkconfig with "
               "CONFIG_BT_ENABLED=y and every other option at its default (Bluedroid host, BLE 5.0 features y, "
               "VHCI, DTM/scan/adv/connection/security y, CCA mode NONE, BLE QA test n, ESP_PHY_MAC_BB_PD n, "
               "BLE_LOG_ENABLED n, CHECK_CONNECT_IND_ACCESS_ADDRESS n, minimum chip revision 3). Any HCI packet an "
               "application sends through esp_vhci_host_send_packet (esp_bt.h) is in domain, as are peer actions."),
    "dispositions": {
        "no-c3-caller": "no caller exists in any ESP32-C3 configuration of the pinned ESP-IDF v6.1.1",
        "disabled-by-esp-idf": ("every route into the body starts at an ESP-IDF caller compiled only under a "
                                "non-default Kconfig option, or passes through a name a default-configuration ROM "
                                "linker script binds to 0; no archive or default-configuration caller reaches it"),
    },
    "method": ("btreach.py builds an anchor- and addend-aware reference graph over every section of the pinned "
               "C3 archives (libbtdm_app_flash.a excluded: ESP-IDF links one or the other), then closes it from "
               "bt-roots.json: 'live' roots are the ESP-IDF bt.c references guarded only by default-on options; "
               "'gated' roots are references behind non-default options; 'stub' names are bound to 0 by "
               "esp32c3.rom.ble_cca.ld and esp32c3.rom.ble_test.ld in the default configuration. refscan.py "
               "(evidence/c3-snowball-08/libpp) cross-checks every no-c3-caller body: its references are a subset "
               "of btreach's in-edges."),
}

FLASH_HEADER = {
    **HEADER,
    "archive": "libbtdm_app_flash.a",
    "archive_fields": ["libbtdm_app_flash.a"],
    "archive_sha256": "7b17f76f7e63554ecc4cbb72cc94e1203a80804bebf68461a888817d28ce6ecf",
    "gate": ("CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY (default n; selected only by CONFIG_BT_CTRL_LE_LOG_EN, default n): "
             "components/bt/controller/CMakeLists.txt links libbtdm_app_flash.a instead of libbtdm_app.a only "
             "with it, so no default-configuration image contains any body of this archive. Each body's 'gates' "
             "names the ESP-IDF roots (bt-flash-roots.json) through which the flash-only configuration reaches it."),
    "method": ("btreach.py over libbtdm_app_flash.a (libbtdm_app.a excluded) from bt-flash-roots.json: every "
               "ESP-IDF reference is a gated root (CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY plus its own bt.c guard), and "
               "the default ROM-script stubs apply as for the IRAM controller. Outside the closure: no-c3-caller; "
               "inside: disabled-by-esp-idf. tools/caller_census.py --archive libbtdm_app_flash.a cross-checks "
               "the no-c3-caller set: no census caller lies outside it."),
}


ROOT_WHY = {
    "esp_ble_internalTestFeaturesEnable": "exported, declared in no ESP-IDF header; esp_bt_vs.h (C3) calls the "
        "commands it installs Espressif-internal and says applications should not call it (headerless export: not "
        "public API)",
    "bt_stack_enableEchoVsCmd": "exported, declared in no ESP-IDF header; esp_bt_vs.h (C3) names it only in a comment "
        "and says these init functions are for Espressif's host only (no ESP-IDF host calls it)",
    "hci_cmd_desc_tab_le": "a flash table whose name esp32c3.rom.ld binds to the mask-ROM table (the assignment wins, "
        "so the flash table is never linked) and which no flash code references; the ROM table points at ROM's own "
        "copies, which the rev0/rev3/rev101 ROM ELFs carry under the same names",
    "hci_cmd_desc_tab_ctrl_bb": "as hci_cmd_desc_tab_le (esp32c3.rom.ld binds the name to the ROM table)",
}


def explain(key, row):
    key = key.split("::")[-1]
    if not row["in_edges"] or all(e.endswith(f":.rodata.{key}") for e in row["in_edges"]):
        why = ("No relocation names the body, its section symbol or a .LANCHOR alias in any section of the pinned "
               "C3 archives (btreach.py; refscan.py agrees), apart from its own jump table where it has one")
    else:
        roots = [r for r in row["dead_roots"] if not r.startswith("libbtdm_app")] or \
            [r for r in row["in_edges"] if not r.startswith("libbtdm_app")]  # a cycle through its jump table
        why = ("Referenced only from code no C3 configuration reaches; every reference chain starts at: " +
               "; ".join("(held) (private; see coordinator)" if r == "(held)" else
                         f"{r} ({ROOT_WHY.get(r, 'exported or static, with no reference and no ESP-IDF declaration')})"
                         for r in roots))
    if row["runs_from"] == "rom":
        why += ("; esp32c3.rom.bt_funcs.ld binds the name to mask ROM, so a retail link would use the ROM copy, but nothing "
                "reaches that copy either: in rev0, rev3 and rev101 no instruction calls the jump-table entry or "
                "the body, no lui/auipc pair materialises either address and no ROM word holds one (romrefs.py), "
                "and no flash code names it, so no slot points at it")
    return why + (". No ESP-IDF v6.1.1 source built for the C3 calls or declares it.")


def dead_roots(nid, bodies):
    seen, roots, todo = set(), set(), [nid]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        ins = bodies.get(n, {}).get("in_edges", [])
        if not ins and n != nid:
            roots.add(n)
        todo.extend(ins)
    return sorted(roots)


def main():
    reach = json.loads(Path(sys.argv[1]).read_text())
    held = json.loads(Path(sys.argv[2]).read_text())
    romrefs = json.loads(Path(sys.argv[5]).read_text())["bodies"]
    bodies, stub_why, gated_why = reach["bodies"], reach["roots"]["stub"], reach["roots"]["gated"]
    target = Path(reach["roots"].get("archive", "libbtdm_app.a")).name
    header = HEADER if target == "libbtdm_app.a" else FLASH_HEADER
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    desk, disp = {}, {}
    counts = collections.Counter()
    for key, e in sorted(ledger.items()):
        if Path(e.get("archive", "")).name != target or e["coverage"] == "whole":
            continue
        name = key.split("::")[-1]
        nid = name if name in bodies and bodies[name]["member"] == e["member"] else f"{e['member']}:{name}"
        b = bodies[nid]
        row = {"member": e["member"], "archive_field": e["archive"], "coverage": e["coverage"],
               "evidence_strength": e.get("evidence_strength"), "runs_from": e.get("runs_from", "flash"),
               "live": b["live"], "any_config": b["any_config"]}
        if e["member"] in held["members"] or name in held["bodies"] or any(s in name for s in held["substrings"]):
            row["verdict"] = "held"
            row["note"] = "held (private); see coordinator"
        elif not b["any_config"] and e.get("runs_from") == "rom" and any(
                any(v[k] for k in ("calls", "pairs", "words")) for v in romrefs[key].values()):
            # 2026-12-18 ruling: a ROM-bound body with no caller even under the override caller set (no flash
            # referrer, no slot the controller's C patches by name) is open ROM-equivalence debt, not a proof
            row["verdict"] = "rom-equiv-debt"
            row["in_edges"] = b["in_edges"]
            row["dead_roots"] = dead_roots(nid, bodies)
        elif not b["any_config"]:
            row["verdict"] = "no-c3-caller"
            row["in_edges"] = b["in_edges"]
            row["dead_roots"] = dead_roots(nid, bodies)
        elif not b["live"]:
            row["verdict"] = "disabled-by-esp-idf"
            row["in_edges"] = b["in_edges"]
            if target == "libbtdm_app.a":
                row["gates"] = [f"{g}: {gated_why[g]}" for g in b["via_gated"]] + \
                               [f"{s}: {stub_why[s]}" for s in b["via_stub"]]
            else:  # every root carries the same archive gate; the header states it once
                row["gates"] = sorted(b["via_gated"] + b["via_stub"])
        elif e.get("runs_from") == "rom":
            row["verdict"] = "rom-bound"
            row["route"] = route(key, e["member"])
        elif e.get("runs_from") == "stub":
            row["verdict"] = "open-static"
            row["note"] = ("retail's body is a static (LOCAL) symbol of its object, reached through that object's own "
                           "table; the ledger C defines the global name, which the default ROM script binds to 0 "
                           "(runs_from stub, graded_built_audit agrees), so the C cannot replace the retail body "
                           "until the whole object is reconstructed")
        else:
            row["verdict"] = "board"
            row["route"] = route(key, e["member"])
        counts[row["verdict"]] += 1
        desk[key] = row
        if row["verdict"] in ("no-c3-caller", "disabled-by-esp-idf"):
            disp[key] = {"member": e["member"], "disposition": row["verdict"], "in_edges": b["in_edges"],
                         **({"gates": row["gates"]} if "gates" in row else {}),
                         **({"dead_roots": row["dead_roots"], "reason": explain(key, row)} if "dead_roots" in row else {}),
                         "runs_from": e.get("runs_from", "flash")}
    # held names stay out of tracked output (coordinator 2026-12-21): only the count is recorded, and a held
    # symbol that appears as another body's in-edge, root or gate is written as "(held)"
    def is_held(node):
        parts = node.split(":")
        name = parts[-1]
        member = bodies.get(node, {}).get("member") or (parts[-2] if len(parts) > 1 else "")
        return member in held["members"] or name in held["bodies"] or any(x in name for x in held["substrings"])

    def scrub(values):
        return sorted({"(held)" if is_held(v) else v for v in values})

    for rows in (desk, disp):
        for row in rows.values():
            for field in ("in_edges", "dead_roots"):
                if field in row:
                    row[field] = scrub(row[field])
            if "gates" in row and target != "libbtdm_app.a":
                row["gates"] = scrub(row["gates"])
    for key, row in disp.items():
        if "reason" in row:
            row["reason"] = explain(key, row)
    held_count = sum(1 for row in desk.values() if row["verdict"] == "held")
    desk = {k: row for k, row in desk.items() if row["verdict"] != "held"}
    out = {"counts": dict(counts), "held": {"count": held_count, "note": "held (private); see coordinator"},
           "bodies": desk}
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    Path(sys.argv[4]).write_text(json.dumps({**header, "bodies": disp}, indent=1, sort_keys=True) + "\n")
    print(dict(counts), file=sys.stderr)


if __name__ == "__main__":
    main()
