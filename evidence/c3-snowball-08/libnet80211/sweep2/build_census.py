#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build sweep2/census.json (n80-sweep2, 2026-12-22): every one-way branch site of every libnet80211
entry that is `partial` and in the default domain (README "Not in the default domain" bodies, i.e.
terminal no-c3-caller / disabled-by-esp-idf dispositions, excluded; tools/c3_dispositions.py), with the
regress class letter (tools/partial_classes.py), whether tools/infeasible_sites.json approves it, and
the post-audit class.

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC > census.json

Held bodies and held sites are read from the untracked local/embargo/n80-refresh-held.json (the
coordinator's list, as for refresh/build_census.py) and appear only as counts ("held"). Every other
site must be named in CLASSES below (per site, or "*" for the rest of a body), so nothing is classified
by default; the build fails on an unclassified site."""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]

VOCAB = {
    "approved": "in tools/infeasible_sites.json (independently reviewed)",
    "proof for review": "a PROOF-*.md in this directory, submitted for independent review",
    "proof pending (conditional)": "another lane's PROOF is written but waits on the named lemma or census (its README says which)",
    "proof candidate": "a route is named in the note; no proof written",
    "debt: points-to": "needs the heap/points-to lemma named in `lemma` (pointsto/DEBT-pointsto.md: none closes yet)",
    "debt: global-writer": "a global field; the order-independent globflow census is cited and its residue named in `lemma`",
    "debt: in-domain race arm": "the other arm is reachable in domain by a race no per-body case models",
    "open-caller": "entry NULL test with at least one caller guardnn (with [P-abort-PMP]) cannot show non-NULL",
    "open": "no route with today's tools; the note says what is missing",
}

# lemma names
NODE0 = "node: ni->vap (node+0) writers (pointsto/DEBT-pointsto.md, node/README.md)"
VAP = "vap: field writers (pointsto/DEBT-pointsto.md)"
EB = "eb/TX descriptor (pointsto/eb/README.md)"
GIC436 = ("g_ic index rows (+436): a1222-n80/CENSUS-a1222-gic436.md: INDEXED rows 7-11 need the node lemma "
          "(node+308 slot, TIM AID), rows 12-13 a +320 table-cell lemma, one BULK row held")
GIC628 = ("g_ic index rows (+628): census-gic628.txt: nonzero INDEXED rows ieee80211_set_tim 0x4a/0x66 (TIM bit at "
          "+431+AID/8; AID bound is node+38: node lemma), ieee80211_mt_key_set_mask 0x1a (+456+4*idx, idx from "
          "libespnow: peer-index bound), ieee80211_ccmp_decrypt 0x194/0x196 (+320 table-cell lemma); held rows "
          "(counts in the census file); BULK scan_profile_check 0x640 (length) and wifi_connect_process 0x2b6 (index)")
IPC = "IPC message: msg+4 handler stores at the ieee80211_ioctl call sites (pointsto step 3: ipc escapes)"

# notes
ASSERT = "entry NULL-argument assert (wifi_log, then j .)"
WAPI = ("g_ic+628 (WAPI ops table): only non-zero direct writer ieee80211_register_wapi_cb is compiled out "
        "(CONFIG_ESP_WIFI_WAPI_PSK default n; refresh/CANDIDATE-wapi-gate.md); the all-time invariant still "
        "fails on the census residue in `lemma` (re-run order-independent: census-gic628.txt)")
WAPIDEP = WAPI + "; executed only on the first test's non-NULL arm"
NIVAP = "ni->vap (ni+0) NULL test on a loaded heap field"
GIC436N = ("g_ic+436 (wpa_funcs table) NULL test. Lifecycle ruling (2026-12-22, a1222-n80): calls before "
           "esp_wifi_init returns or concurrent with esp_wifi_deinit are out of domain, so the direct writers "
           "(register/unregister in esp_supplicant_init/deinit) leave it non-NULL; the all-time part rests on "
           "the +436 INDEXED/BULK residue (review 71 reopened review 53's fact)")
PMP = "PROOF-sweep2-pmp-guarded-args.md: every caller NN with [P-abort-PMP] (review 70)"
FRAMELEN = "frame-length assert after the IE writers (strength-out: not attempted; memory-safety adjacent, coordinator to assign)"
CHM = ("chm_get_chan_info() returns NULL iff the channel byte is outside 1..14 (its own range test; the "
       "non-NULL return is g_chm+84+12*(ch-1)); 12-18 callee-return rule: in domain iff that byte can be 0 "
       "or >14 here, so the source of the scan channel byte at every caller decides (a points-to question "
       "for the scan-op object)")
HWMASK = ("g_ic+581/582 state masks (globals README item 1); direct writers are wifi_hw_start/stop, "
          "wifi_rf_phy_enable/disable, wifi_stop_process, wifi_init_process (order-independent globflow, "
          "this lane's run; the +580..583 section names a held body and is not committed); the id-0 "
          "power-save ordering and mesh-gated ids are not closed")
GIC20 = ("g_ic+20 (AP vap) NULL test. census-gic20.txt (order-independent): direct writers wifi_create_softap "
         "0x4c/0x10e and wifi_destroy_softap 0x54; INDEXED rows bounded away except ieee80211_ccmp_decrypt "
         "(table-cell lemma); 5 rows naming held bodies withheld. NULL is a real value (STA-only mode), so "
         "closing needs every caller gated on AP mode, which is not shown")


def S(cls, note, lemma=None):
    d = {"class": cls, "note": note}
    if lemma:
        d["lemma"] = lemma
    return d


CLASSES = {
 "ampdu_dispatch": {"0x6": S("debt: points-to", "strength-ht: back-pointer test on a heap field", NODE0)},
 "cnx_connect_op": {"0xd4": S("debt: points-to", WAPI, GIC628), "0xd8": S("debt: points-to", WAPIDEP, GIC628)},
 "cnx_connect_to_bss": {"0x13e": S("proof candidate", "assert that s6 is non-NULL, where s6 = g_ic+16 (STA vap) loaded once at +0x26 (a register, so only the value at that load matters). The +16 writer census is complete and approved (ptapply/census-gic16.txt, review 68: wifi_create_sta/wifi_destroy_sta under IPC handlers); left: a lifecycle argument over the two callers, cnx_csa_fn_process (from ieee80211_csa) and cnx_do_handoff_internal (from wifi_sta_connect_internal_process), that every entry runs with the STA vap created"),
                        "0x142": S("debt: points-to", "assert that the BSS node's vap (node+0, loaded at +0x12c) equals the STA vap in s6", NODE0)},
 "cnx_do_handoff": {"0x290": S("debt: points-to", GIC436N, GIC436),
                    "0x320": S("debt: points-to", "vap+320 re-read (hook-audit: wpa_cb_16 hook stores 2)", VAP),
                    "0x398": S("debt: points-to", "two wifi_sta_get_prof_password reads; s_wifi_nvs+47 writers include NVS item-table stores (ESC_MEM, heap)", "NVS item-table destination pointers (proofs2)")},
 "cnx_node_is_existing": {"0xa": S("debt: global-writer", GIC20, "g_ic+20: ccmp_decrypt table-cell row; caller AP-mode gating")},
 "cnx_node_join": {"0x24": S("debt: points-to", NIVAP, NODE0)},
 "cnx_node_leave": {"0xe": S("proof for review", ASSERT + "; " + PMP + " (14 callers)"),
                    "0x16": S("debt: points-to", NIVAP, NODE0),
                    "0x1f8": S("debt: points-to", "strength-cnx: vap+236 re-read after about ten callees", VAP)},
 "cnx_node_search": {"0x1c": S("debt: global-writer", GIC20 + "; 31 call sites plus the net80211_funcs table", "g_ic+20: ccmp_decrypt table-cell row; caller AP-mode gating")},
 "cnx_remove_rc": {"0x106": S("debt: points-to", "g_cnxMgr+0xfde re-read after three _free calls and a memset of the entry; the entry extent is a heap question", "g_cnxMgr entry extent (heap)")},
 "cnx_sta_leave": {"0x148": S("debt: points-to", WAPI, GIC628), "0x14c": S("debt: points-to", WAPIDEP, GIC628)},
 "cnx_update_bss_more": {"0x54": S("proof candidate", "g_ic+16 (STA vap) NULL test on the g_ic+116 (mesh) non-NULL path; reached only non-NULL. The +16 writer census is complete and approved (ptapply/census-gic16.txt, review 68) and the +116 writers are ieee80211_ifattach and the mesh_quick init/deinit (this lane's order-independent run); what decides it is a domain question: whether a mode change that destroys the STA vap can run while the mesh quick table is set (if yes, a case; if no, a proof)")},
 "hostap_auth_open": {"0x10": S("open-caller", ASSERT + "; hostap_recv_mgmt +0x264 is NN with [P-abort-PMP] (sb at +0x246 through a0), +0x632 reloads a0 from s2+236 with no dereference before the call (vap+236 stability)", VAP),
                      "0x16": S("debt: points-to", NIVAP, NODE0)},
 "hostap_handle_timer_process": {"0x18": S("open-caller", ASSERT + "; ieee80211_hostap_handle +0x38 passes lw a0,4(a0): the timer message's argument word", IPC)},
 "hostap_input": {"0xc2": S("open", "fifth argument (s10) NULL assert; reached through ROM/libpp receive slots, needs the slot callers' a4 (CFG tracer, review 56 taint56 or the run-D slot tables)")},
 "hostap_recv_mgmt": {"0x34": S("debt: points-to", NIVAP, NODE0),
                      "0x686": S("debt: points-to", "assert on a5 = lw 236(s2) (vap+236, the BSS node)", VAP),
                      "0x68c": S("debt: points-to", "assert on s3 (vap from a node)", NODE0)},
 "ieee80211_add_extcap": {"0x7e": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-extcap (g_ic+572 bit 0; only direct writer wifi_ioctl_ht2040_set, esp_private); A-1222 hold kept",
                                    "g_ic index rows (+572): census-gic572.txt: nonzero INDEXED rows ieee80211_set_tim (node lemma), ieee80211_mt_key_set_mask (peer index), ieee80211_ccmp_decrypt (table cell); held rows")},
 "ieee80211_add_htcap_body": {"0x10": S("debt: points-to", "strength-ht: back-pointer test on a heap field", NODE0)},
 "ieee80211_add_htinfo_body": {"0x12": S("debt: points-to", "strength-ht: back-pointer test on a heap field", NODE0)},
 "ieee80211_alloc_proberesp": {"0x2c": S("debt: points-to", NIVAP, NODE0), "0x316": S("open", FRAMELEN)},
 "ieee80211_ampdu_reorder": {"0x1c": S("proof for review", "a1 NULL test; " + PMP + " (2 callers, both NN only with the rule); slot 92 entry as PROOF-ht-open-rom (re-checked in rom-slots.txt)")},
 "ieee80211_assoc_req_construct": {"0x2c": S("debt: points-to", NIVAP, NODE0),
                                   "0x3a2": S("debt: points-to", WAPI, GIC628), "0x3a6": S("debt: points-to", WAPIDEP, GIC628),
                                   "0x4fe": S("open", FRAMELEN)},
 "ieee80211_assoc_resp_construct": {"0x18": S("debt: points-to", NIVAP, NODE0), "0x35a": S("open", FRAMELEN)},
 "ieee80211_auth_construct": {"0x118": S("debt: points-to", "vap+312 re-read; nested window closed (ptapply/WINDOWS-vap.md), other contexts need the converged --channels contexts", VAP)},
 "ieee80211_beacon_alloc": {"0x22": S("open", "ni NULL assert; guardnn refuses the caller analysis (indirect jr at 0x1a6, no jump table); ieee80211_hostap_send_beacon_process is a timer-slot root"),
                            "0x2a": S("debt: points-to", NIVAP, NODE0),
                            "0x1c4": S("open", "beacon_construct length vs allocation (strength-out: not attempted)")},
 "ieee80211_crypto_encap": {"0x6": S("open-caller", "ROM-bound (esp32c3.rom.ld:907); with [P-abort-PMP] ieee80211_auth_construct +0x222 and ieee80211_encap_esfbuf are NN, ieee80211_setup_robust_mgmtframe +0x18 stays NOT-NN; slot 68 is read by the ROM ieee80211_encap_esfbuf copy (taint56, all three revisions)")},
 "ieee80211_encap_amsdu": {"0xde": S("debt: points-to", "re-read of a heap field", EB)},
 "ieee80211_encap_esfbuf": {"0x36": S("proof for review", "entry a0 NULL assert (s2 = a0 at +0x1a); PROOF-sweep2-encap-esfbuf-open-rom.md: both flash callers NN; slot 52 of net80211_funcs is read only by the ROM ieee80211_output_process copy (taint56, rev0/rev3/rev101), which romref56 shows nothing references but its own stub, and the stub nothing"),
                            "0x3e": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_getcapinfo": {"0x4": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_hostap_attach": {"0x4c": S("debt: global-writer", "g_ic+20 (AP vap) NULL test; only caller wifi_softap_start (net80211_funcs+200); census-gic20.txt", "g_ic+20: ccmp_decrypt table-cell row; SoftAP start ordering"),
                             "0x70": S("debt: points-to", "assert on g_ic+436 (lw 436(a5)) NULL: " + GIC436N, GIC436),
                             "0x9e": S("debt: points-to", "assert on vap+316 (lw a4,316(s0))", VAP)},
 "ieee80211_ht_attach": {"0x172": S("debt: points-to", "vap+324 bit 19; nested window closed with one aliasing premise (ptapply/WINDOWS-vap.md)", VAP)},
 "ieee80211_ht_updateparams": {"0x22": S("debt: points-to", "strength-ht: back-pointer test on a heap field", NODE0)},
 "ieee80211_ioctl_process": {"0x62": S("debt: points-to", "handler (msg+4) NULL; case 1 labelled fail-closed (a1222-n80); A-1222 hold kept", IPC)},
 "ieee80211_mgmt_output": {"0x12": S("open-caller", ASSERT + "; with [P-abort-PMP] ieee80211_send_sa_query +0x92 and ht_action_output +0x2a stay NOT-NN (entry-argument chains, not pursued here)"),
                           "0x1a": S("debt: points-to", NIVAP, NODE0),
                           "0x246": S("debt: points-to", "strength-out MGMT-OUTPUT-AUDIT.md (re-read after the timer-arm window)", NODE0),
                           "0x24e": S("debt: points-to", "vap+312 re-read; nested window open (ptapply/WINDOWS-vap.md)", VAP)},
 "ieee80211_parse_htcap": {"0xc": S("proof for review", ASSERT + " (a0); " + PMP + " (2 callers)"),
                           "0xe": S("open-caller", ASSERT + " (a1); ieee80211_ht_updatehtcap +0x1e and ieee80211_ht_updateparams +0x52 pass a loaded a1 (NOT-NN with [P-abort-PMP])")},
 "ieee80211_parse_wapi": {"0x38": S("debt: points-to", WAPI, GIC628), "*": S("debt: points-to", WAPIDEP, GIC628)},
 "ieee80211_phy_init": {"0x9a": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-band (band != 1), waits for globals PROOF-update-channel-local §2-3 (vif+322, ni+171, ni+684 lemmas); A-1222 hold kept", NODE0 + "; vif+322")},
 "ieee80211_send_deauth_no_bss": {"0x4a": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_send_mgmt": {"0x12": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_send_proberesp": {"0x8": S("open-caller", ASSERT + "; hostap_recv_mgmt +0x564 passes a0 reloaded from s2+236 (vap+236, the BSS node) with no dereference before the call (NOT-NN with [P-abort-PMP])", VAP),
                              "0xe": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_send_setup": {"0x46": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_setup_htrates": {"*": S("debt: points-to", "strength-ht: back-pointer at 0x16, node rate count at 0xbc", NODE0)},
 "ieee80211_setup_phy_mode": {"0xa": S("proof for review", ASSERT + "; " + PMP + " (3 callers)"),
                              "0x12": S("debt: points-to", NIVAP, NODE0)},
 "ieee80211_setup_ratetable": {"0xa6": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-band, as ieee80211_phy_init 0x9a; A-1222 hold kept", NODE0 + "; vif+322"),
                               "0xe2": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-vap416 (vap+416 != 0); A-1222 hold kept", VAP)},
 "ieee80211_tx_mgt_cb": {"*": S("debt: points-to", "strength-out: bit 19 re-read of a heap field", EB)},
 "ieee80211_update_channel": {"0xf4": S("debt: points-to", "globals PROOF-update-channel-local.md is conditional on vif+322, ni+171, ni+684 lemmas", NODE0 + "; vif+322")},
 "scan_add_ssid_do.constprop.0": {"0xfc": S("debt: points-to", GIC436N, GIC436), "0x138": S("debt: points-to", GIC436N, GIC436),
                                  "0x17c": S("debt: points-to", GIC436N, GIC436),
                                  "0x1bc": S("debt: points-to", WAPI, GIC628), "0x1c0": S("debt: points-to", WAPIDEP, GIC628),
                                  "0x1d0": S("debt: points-to", WAPIDEP, GIC628)},
 "scan_next_channel": {"0x5c": S("open", "callee-return assert (strength-cnx); needs the callee's in-domain return set (12-18 callee-return rule)")},
 "scan_op_start": {"0x4e": S("open", CHM)},
 "scan_parse_beacon": {"0xb0": S("open", CHM)},
 "scan_profile_check": {"0x47c": S("open", "g_ic+436 NULL arm; a1222-n80 does not claim it; A-1222 hold kept", GIC436),
                        "0x1e6": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-scan-profile-tablenull; A-1222 hold kept", GIC436),
                        "0x2a0": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-scan-profile-tablenull; A-1222 hold kept", GIC436),
                        "0x4fc": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-scan-profile-tablenull; A-1222 hold kept", GIC436),
                        "0x582": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-scan-profile-tablenull; A-1222 hold kept", GIC436),
                        "*": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-scan-profile-slots (wpa_funcs slot +56/+60 NULL); A-1222 hold kept", GIC436)},
 "sta_rx_eapol": {"0x192": S("debt: points-to", WAPI, GIC628), "0x198": S("debt: points-to", WAPIDEP, GIC628)},
 "wifi_assert": {"0x0": S("open", "the assert arm is the union of 44 libpp call sites' conditions, several held by the libpp lane")},
 "wifi_connect_process": {"0xf6": S("debt: in-domain race arm", "review 62 rejected the proof: deinit/re-init through an aborted ioctl wait (proofs2)"),
                          "0x104": S("debt: points-to", "s_wifi_nvs destination pointers (ESC_MEM) (proofs2)", "NVS item-table destination pointers (proofs2)")},
 "wifi_hw_start": {"0x54": S("debt: global-writer", HWMASK, "g_ic+581/582 ordering (power-save id 0, mesh-gated ids)")},
 "wifi_hw_stop": {"0x50": S("debt: global-writer", HWMASK, "g_ic+581/582 ordering (power-save id 0, mesh-gated ids)")},
 "wifi_rf_phy_disable": {"0x18": S("debt: global-writer", HWMASK, "g_ic+581/582 ordering (power-save id 0, mesh-gated ids)")},
 "wifi_rf_phy_enable": {"0x1c": S("debt: global-writer", HWMASK, "g_ic+581/582 ordering (power-save id 0, mesh-gated ids)")},
 "wifi_softap_set_config": {"0x146": S("proof pending (conditional)", "a1222-n80 PROOF-a1222-softap-config §2 (wpa_funcs+80 NULL); A-1222 hold kept", GIC436)},
 "wifi_softap_stop": {"0x120": S("debt: points-to", "assert on g_ic+436 (lw a5,436(s1)) NULL: " + GIC436N + "; the body is also net80211_funcs slot 204", GIC436)},
}

# Bodies whose every one-way site is approved but which stay partial for another reason.
ALL_APPROVED_NOTES = {
    "ieee80211_ampdu_reorder": "strong after review 78 (0x1c approved; ledger_sync)",
    "wifi_get_sta_list_process": ("strength-ioctl domain check (strength_hold): counted arms 0x22, 0x11c->0xdc and "
                                  "0xd8->0xdc are reached only by cases not shown in domain; the node+50 writers need "
                                  "the node points-to lemma, so in-domain witnesses cannot be screened yet"),
}


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    ledger = json.load(open(ROOT / "ledger/esp32c3.json"))["entries"]
    held = json.load(open(ROOT / "local/embargo/n80-refresh-held.json"))
    held_bodies, held_sites = set(held["held_bodies"]), held["held_sites"]
    withheld = collections.Counter()
    out, counts, missing = {}, collections.Counter(), []
    lemmas = collections.Counter()
    for body in sorted(pc):
        if body in held_bodies:
            withheld["bodies"] += 1
            withheld["sites"] += len(pc[body]["sites"])
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges = rc["conditional_branch_edges"]
        bd = rc.get("beyond_domain_sites") or {}
        approved = {hex(int(r["site"], 16)) for r in inf.get(body, [])}
        table = CLASSES.get(body, {})
        rows, nheld = {}, 0
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            hs = held_sites.get(body, [])
            if h in hs or ("*" in hs and h not in table):
                withheld["sites"] += 1
                nheld += 1
                continue
            if h in approved:
                c = S("approved", "tools/infeasible_sites.json")
            else:
                c = table.get(h) or table.get("*")
                if c is None:
                    missing.append(f"{body} {h}")
                    continue
            row = dict(regress_class=letter, outcomes_reached=edges.get(site, edges.get(h)), **c)
            if site in bd or h in bd:
                row["beyond_domain"] = (bd.get(site) or bd.get(h))["reasons"]
            rows[h] = row
            counts[c["class"]] += 1
            if c.get("lemma"):
                lemmas[c["lemma"].split(":")[0]] += 1
        if not rows:
            withheld["bodies_with_only_held_sites"] += 1
            continue
        e = ledger[body]
        rec = dict(branch_coverage=e.get("branch_coverage"), sites=rows)
        if nheld:
            rec["held_sites"] = nheld
        if e.get("strength_hold"):
            rec["strength_hold"] = e["strength_hold"].split(":")[0] if e["strength_hold"].startswith("audit A-1222") else e["strength_hold"][:40] + "..."
        if all(r["class"] == "approved" for r in rows.values()) and not nheld:
            rec["all_one_way_sites_approved"] = ALL_APPROVED_NOTES.get(body, "")
            if body not in ALL_APPROVED_NOTES:
                missing.append(f"{body}: every site approved but no ALL_APPROVED_NOTES entry")
        out[body] = rec
    if missing:
        raise SystemExit("unclassified: " + ", ".join(missing))
    doc = dict(schema="c3-strength-census/1", archive="libnet80211.a",
               archive_sha256="ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290",
               lane="claude/n80-sweep2", date="2026-12-22",
               scope=("every one-way site of every libnet80211 entry with evidence_strength partial and an "
                      "in-domain caller (README 'Not in the default domain' bodies excluded) at main a7088e06"),
               bodies_in_scope=len(pc),
               graded_at="main a7088e06 (tools/regress.py --keys --case-edges on a build host; all accepted)",
               classes=VOCAB, counts=dict(sorted(counts.items())), lemma_counts=dict(sorted(lemmas.items())),
               total=sum(counts.values()) + withheld["sites"],
               held=dict(note="held (private); see coordinator. Counts only.", **withheld), bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
