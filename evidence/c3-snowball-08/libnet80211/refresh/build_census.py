#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build refresh/census.json (n80-refresh, 2026-12-21): every one-way branch site of every
libnet80211 `partial` body, with the regress class letter (tools/partial_classes.py), whether
tools/infeasible_sites.json already approves it, its earlier lane class, and the refreshed class.

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B build_census.py PC.json RC > census.json

KEYS is the list of libnet80211 ledger keys with evidence_strength partial at the base commit.
Held bodies and held sites are read from the untracked local/embargo/n80-refresh-held.json and appear
in the output only as counts ("withheld").
The refreshed classes are the table CLASSES below (one line per site or per body); a site the
table does not name fails the build, so nothing is classified by default."""
import json, re, sys, os, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
E = HERE.parent

# refreshed class vocabulary
VOCAB = {
    "approved": "already in tools/infeasible_sites.json (reviewed); the body is partial for other sites",
    "closed: case": "two-way now through a new in-domain case in this commit range",
    "proof for review": "a PROOF-*.md in this directory, submitted for independent review",
    "proof pending review (n80-proofs2)": "a proof on claude/n80-proofs2 (0e351760), not yet merged or reviewed",
    "case-able": "an in-domain case can reach the other arm with the existing fixture mechanisms; not built here",
    "proof candidate": "a route with today's tools is identified (named in the note); not written here",
    "open-caller": "entry NULL test where guardnn finds a NOT-NN caller; needs that caller's own chain",
    "open": "no route found with today's tools; the note says what is missing",
    "debt: heap points-to": "needs a heap points-to lemma (still debt per the 2026-12-21 rulings)",
    "debt: in-domain race arm": "the other arm is reachable in domain by a race no per-body case can model",
    "disabled-by-esp-idf (body)": "the body's only callers are compiled out in the default build",
}

ASSERT = "entry NULL-argument assert (wifi_log, then j .)"
WAPI = ("g_ic+628 (WAPI ops table) is non-NULL only after ieee80211_register_wapi_cb, reached only from "
        "libwapi esp_wifi_internal_wapi_init (esp_private), called only under CONFIG_ESP_WIFI_WAPI_PSK "
        "(default n); CANDIDATE-wapi-gate.md: direct writers settled, indexed/bulk/escape residue and 3 held rows left")
OWE_BEACON = ("other arm reached only by hook-audit2-labelled cases whose scan_parse_owe_opclass_chan stub "
              "result disagrees with the retail function; twins with consistent OWE transition element bytes "
              "(as done for scan_profile_check, b22b3498) are in domain (received-frame content)")
NIVAP = "ni->vap (ni+0) NULL test: heap field (strength-out); no lemma closed by the 12-21 points-to steps"
MAXBW = ("re-test of g_ic+16 (STA vap pointer, a global field) against the vap loaded at 0x0e/0x18. Window "
         "argument as in proofs2 PROOF-wcp-gic116: the body's roots are ppTask classes (cg.py ctx: receive "
         "slots, ieee80211 timer, sta_rx_cb); the window runs only ieee80211_is_40mhz_valid_bw's regdomain "
         "getters, whose one wifi_log (get_channel_max_bandwidth +0x6a, ERROR) needs a1 == NULL, excluded by "
         "is_40mhz_valid_bw's `beqz a0` at +0x18; direct writers wifi_create_sta 0x4c/0x120 and "
         "wifi_destroy_sta 0x4c run only under IPC handlers (refresh/census-gic16.txt). Not closed: the "
         "census has premise E's escape rows plus two ESC_MEM rows (chm_init 0xdc stores &g_ic, scan_start "
         "0xe0 stores &g_ic+304 into heap objects), which need heap reasoning; not a race-case "
         "(the review-62 re-init memset runs only on the new ppTask, after the survivor is deleted)")
PROOFS2 = "claude/n80-proofs2 0e351760, proofs2/README.md"

def S(cls, note): return {"class": cls, "note": note}

CLASSES = {
 "ampdu_dispatch": {"0x6": S("debt: heap points-to", "strength-ht: heap-field back-pointer test")},
 "chm_set_home_channel": {"0x12": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (7 callers NN)")},
 "cnx_connect_op": {"0xd4": S("proof candidate", WAPI), "0xd8": S("proof candidate", WAPI + " (executed only on 0xd4's non-NULL arm)")},
 "cnx_connect_to_bss": {"0x13e": S("open", "s6 NULL test then assert; s6 is a callee/heap-derived value (strength-cnx); no guardnn route (not an entry argument)"),
                        "0x142": S("open", "as 0x13e")},
 "cnx_do_handoff": {"0x290": S("proof candidate", "g_ic+436 (wpa_funcs table pointer) NULL test: a global field, so globflow applies (not censused here); writers are esp_wifi_register/unregister_wpa_cb_internal and the g_ic memset. NULL is a real value (before esp_supplicant_init, after esp_supplicant_deinit), so the question is whether those writers can run between this body's reads (cg.py ctx of both sides) plus the escape residue"),
                    "0x320": S("debt: heap points-to", "vap+320 re-read (hook-audit: wpa_cb_16 hook stores 2); heap field"),
                    "0x398": S("debt: heap points-to", "strength-cnx: two wifi_sta_get_prof_password reads; s_wifi_nvs+47 writers include NVS item-table stores (ESC_MEM, heap) as for wifi_connect_process 0x104 (proofs2)")},
 "cnx_node_is_existing": {"0xa": S("open", "g_ic+20 (AP vap) NULL test: global field (not censused here); NULL in STA-only mode, so the question is whether every caller (incl. net80211_funcs slot readers) is gated on AP mode; not settled")},
 "cnx_node_join": {"0x1c": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (1 caller NN)"),
                   "0x24": S("debt: heap points-to", "ni->vap NULL test (heap field)")},
 "cnx_node_leave": {"0xe": S("open-caller", ASSERT + "; ap_sa_query_timeout_process +0xb2 passes a NOT-NN a0 (guardnn)"),
                    "0x16": S("debt: heap points-to", "ni->vap NULL test (heap field)"),
                    "0x1f8": S("debt: heap points-to", "strength-cnx: vap+236 re-read after about ten callees")},
 "cnx_node_search": {"0x1c": S("open", "g_ic+20 (AP vap) NULL test, as cnx_node_is_existing 0xa; 31 call sites plus the net80211_funcs table")},
 "cnx_remove_rc": {"0x106": S("debt: heap points-to", "strength-cnx: g_cnxMgr+0xfde re-read after three _free calls and a memset of the entry; the entry extent is a heap/points-to question")},
 "cnx_sta_leave": {"0x148": S("proof candidate", WAPI), "0x14c": S("proof candidate", WAPI + " (executed only on 0x148's non-NULL arm)")},
 "cnx_update_bss_more": {"0x54": S("proof candidate", "g_ic+16 (STA vap) NULL test: global field (direct writers wifi_create_sta/wifi_destroy_sta, refresh/census-gic16.txt); NULL in STA-less modes is a real value; caller context (cg.py ctx) decides between a proof and a hang case")},
 "esp_wifi_op_class_supported_internal": {"0x78": S("proof candidate", "esp_wifi_get_band_mode return 2/3: cite the approved PROOF-band-mode (review 29, evidence/c3-snowball-07/smartconfig/proofs); moves nothing while 0x27a.. stand"),
                                          "*": S("disabled-by-esp-idf (body)", "strength-ioctl: CONFIG_ESP_WIFI_MBO_SUPPORT (default n), no in-domain caller")},
 "hostap_auth_open": {"0x10": S("open-caller", ASSERT + "; both callers (hostap_recv_mgmt +0x264, +0x632) NOT-NN in guardnn"),
                      "0x16": S("debt: heap points-to", "ni->vap NULL test (heap field)")},
 "hostap_handle_timer_process": {"0x18": S("open-caller", ASSERT + "; ieee80211_hostap_handle +0x38 passes a loaded value (NOT-NN)")},
 "hostap_input": {"0xc2": S("open", "fifth argument (s10) NULL assert; reached through ROM/libpp receive slots, needs the slot callers' a4 (romslots CFG tracer)")},
 "hostap_recv_mgmt": {"0x2c": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (hostap_input +0x504 NN)"),
                      "0x34": S("debt: heap points-to", "ni->vap NULL test (heap field)"),
                      "0x686": S("open", "strength-cnx: assert on a5 (loaded value); not an entry argument"),
                      "0x68c": S("debt: heap points-to", "strength-cnx: assert on s3 (vap from a node; heap field)")},
 "ieee80211_add_htcap_body": {"0x10": S("debt: heap points-to", "strength-ht: heap-field back-pointer test")},
 "ieee80211_add_htinfo_body": {"0x12": S("debt: heap points-to", "strength-ht: heap-field back-pointer test")},
 "ieee80211_alloc_proberesp": {"0x24": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (ieee80211_send_proberesp +0x5a NN)"),
                               "0x2c": S("debt: heap points-to", NIVAP),
                               "0x316": S("open", "frame-length assert after the IE writers (strength-out: not attempted; memory-safety adjacent, coordinator to assign)")},
 "ieee80211_ampdu_reorder": {"0x1c": S("open-caller", "strength-ht: a1 is sta_input/hostap_input's entry a1, reached through ROM/libpp receive slots")},
 "ieee80211_assoc_req_construct": {"0x24": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (ieee80211_send_mgmt +0x76 NN)"),
                                   "0x2c": S("debt: heap points-to", NIVAP),
                                   "0x3a2": S("proof candidate", WAPI), "0x3a6": S("proof candidate", WAPI + " (only on 0x3a2's non-NULL arm)"),
                                   "0x4fe": S("open", "frame-length assert (strength-out: not attempted)")},
 "ieee80211_assoc_resp_construct": {"0x12": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (ieee80211_send_mgmt +0x10a NN)"),
                                    "0x18": S("debt: heap points-to", NIVAP),
                                    "0x35a": S("open", "frame-length assert (strength-out: not attempted)")},
 "ieee80211_auth_construct": {"0x118": S("debt: heap points-to", "strength-out: vap+312 re-read")},
 "ieee80211_beacon_alloc": {"0x22": S("open", "ni NULL assert; guardnn refuses ieee80211_beacon_alloc's caller analysis (indirect jr at 0x1a6, no jump table) and ieee80211_hostap_send_beacon_process is a timer-slot root"),
                            "0x2a": S("debt: heap points-to", NIVAP),
                            "0x1c4": S("open", "beacon_construct length vs allocation (strength-out: not attempted)")},
 "ieee80211_crypto_decap": {"0x6": S("proof for review", ASSERT + "; PROOF-refresh-decap-open-rom.md (3 flash callers NN; slot 96 read only by the unreachable ROM sta_input copy, taint56)")},
 "ieee80211_crypto_encap": {"0x6": S("open-caller", "ROM-bound (esp32c3.rom.ld); flash callers ieee80211_setup_robust_mgmtframe +0x18 and ieee80211_auth_construct +0x222 NOT-NN")},
 "ieee80211_encap_amsdu": {"0xde": S("debt: heap points-to", "strength-out: re-read of a heap field")},
 "ieee80211_encap_esfbuf": {"0x36": S("open", "s2 NULL assert (not the entry a0); address-taken via net80211_funcs_init"),
                            "0x3e": S("debt: heap points-to", NIVAP)},
 "ieee80211_getcapinfo": {"0x4": S("debt: heap points-to", NIVAP)},
 "ieee80211_hostap_attach": {"0x4c": S("proof candidate", "g_ic+20 (AP vap) NULL: global field; only caller wifi_softap_start (net80211_funcs+200); +20 not censused here; caller context not settled"),
                             "0x70": S("open", "assert on a loaded value (strength-cnx)"), "0x9e": S("open", "assert on a loaded value (strength-cnx)")},
 "ieee80211_ht_attach": {"0x172": S("debt: heap points-to", "strength-ht: vap+324 bit")},
 "ieee80211_ht_updateparams": {"0x22": S("debt: heap points-to", "strength-ht: heap-field back-pointer")},
 "ieee80211_max_bandwidth_negotiation_process": {"0xd0": S("proof candidate", MAXBW + "; 0xd0 runs only on 0xc6's unequal arm"),
                                                 "*": S("proof candidate", MAXBW)},
 "ieee80211_mgmt_output": {"0x12": S("open-caller", ASSERT + "; ieee80211_send_sa_query, ht_action_output and cnx_obss_scan_done_cb pass NOT-NN a0"),
                           "0x1a": S("debt: heap points-to", NIVAP),
                           "0x246": S("debt: heap points-to", "strength-out MGMT-OUTPUT-AUDIT.md"),
                           "0x24e": S("debt: heap points-to", "strength-out MGMT-OUTPUT-AUDIT.md")},
 "ieee80211_parse_htcap": {"*": S("open-caller", "ieee80211_ht_updatehtcap +0x1e a0 NOT-NN (guardnn); a1 from ieee80211_ht_updateparams unguarded")},
 "ieee80211_parse_wapi": {"0x38": S("proof candidate", WAPI),
                          "*": S("proof candidate", WAPI + " (executed only on 0x38's non-NULL arm)")},
 "ieee80211_phy_init": {"0x1a": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (8 callers NN)")},
 "ieee80211_recv_action": {"0x0": S("proof for review", ASSERT + "; PROOF-refresh-guarded-args.md (2 callers NN)")},
 "ieee80211_send_deauth_no_bss": {"0x4a": S("debt: heap points-to", NIVAP)},
 "ieee80211_send_mgmt": {"0x12": S("debt: heap points-to", NIVAP)},
 "ieee80211_send_proberesp": {"0x8": S("open-caller", ASSERT + "; hostap_recv_mgmt +0x564 NOT-NN"),
                              "0xe": S("debt: heap points-to", NIVAP)},
 "ieee80211_send_setup": {"0x46": S("debt: heap points-to", NIVAP)},
 "ieee80211_setup_htrates": {"*": S("debt: heap points-to", "strength-ht: heap fields (back-pointer at 0x16, node rate count at 0xbc)")},
 "ieee80211_setup_phy_mode": {"0xa": S("open-caller", ASSERT + "; cnx_update_bss_more +0x36c NOT-NN"),
                              "0x12": S("debt: heap points-to", NIVAP)},
 "ieee80211_tx_mgt_cb": {"*": S("debt: heap points-to", "strength-out: bit 19 re-read of a heap field")},
 "ieee80211_update_channel": {"0xf4": S("debt: heap points-to", "globals PROOF-update-channel-local.md is conditional on vif+322, ni+171, ni+684 lemmas")},
 "scan_add_ssid.isra.0": {"0x94": S("case-able", OWE_BEACON), "0x132": S("case-able", OWE_BEACON)},
 "scan_add_ssid_do.constprop.0": {"0xfc": S("proof candidate", "g_ic+436 (wpa_funcs table) NULL: global field, as cnx_do_handoff 0x290"),
                                  "0x138": S("proof candidate", "as 0xfc"), "0x17c": S("proof candidate", "as 0xfc"),
                                  "0x1bc": S("proof candidate", WAPI), "0x1c0": S("proof candidate", WAPI + " (only on 0x1bc's non-NULL arm)"),
                                  "0x1d0": S("proof candidate", WAPI + " (only on 0x1bc's non-NULL arm)")},
 "scan_next_channel": {"0x5c": S("open", "callee-return assert (strength-cnx); needs the callee's in-domain return set (12-18 callee-return rule)")},
 "scan_op_start": {"0x4e": S("open", "chm_get_chan_info() NULL return assert; callee-return rule: in domain iff the real callee can return NULL for the scan channel")},
 "scan_parse_beacon": {"0xb0": S("open", "chm_get_chan_info() NULL return assert, as scan_op_start 0x4e"),
                       "*": S("case-able", OWE_BEACON)},
 "sta_rx_eapol": {"0x192": S("proof candidate", WAPI), "0x198": S("proof candidate", WAPI + " (only on 0x192's non-NULL arm)")},
 "wifi_assert": {"0x0": S("open", "the assert arm is the union of 44 libpp call sites' conditions, several held by the libpp lane")},
 "wifi_connect_process": {"0xf6": S("debt: in-domain race arm", "review 62 rejected the proof: deinit/re-init through an aborted ioctl wait; " + PROOFS2),
                          "0xfc": S("proof pending review (n80-proofs2)", "PROOF-wcp-gic116.md, conditional on 2 escape rows; " + PROOFS2),
                          "0x104": S("debt: heap points-to", "NVS item-table destination pointers (ESC_MEM); " + PROOFS2)},
 "wifi_hw_start": {"0x54": S("open", "globals README item 1: g_ic+581/582 state masks; id-0 power-save ordering and mesh-gated ids not closed")},
 "wifi_hw_stop": {"0x50": S("open", "as wifi_hw_start 0x54")},
 "wifi_rf_phy_disable": {"0x18": S("open", "as wifi_hw_start 0x54")},
 "wifi_rf_phy_enable": {"0x1c": S("open", "as wifi_hw_start 0x54")},
 "wifi_softap_stop": {"0x120": S("open", "assert on a5 loaded from g_ic (strength-cnx); body is in net80211_funcs slot 204, so ROM/flash slot readers' contexts are needed")},
}


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    # Held bodies and held sites are never named in tracked text (claims-audit rulings, 2026-12-21):
    # they come from an untracked file and appear in the output only as counts.
    held = json.load(open(ROOT / "local/embargo/n80-refresh-held.json"))
    held_bodies, held_sites = set(held["held_bodies"]), held["held_sites"]
    withheld = collections.Counter()
    out = {}
    counts = collections.Counter()
    missing = []
    for body in sorted(pc):
        if body in held_bodies:
            withheld["bodies"] += 1
            withheld["sites"] += len(pc[body]["sites"])
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges = rc["conditional_branch_edges"]
        bd = rc.get("beyond_domain_sites") or {}
        approved = {hex(int(r["site"], 16)) for r in inf.get(body, [])}
        rows = {}
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            hs = held_sites.get(body, [])
            if h in hs or ("*" in hs and h not in CLASSES.get(body, {})):
                withheld["sites"] += 1
                continue
            reached = edges.get(site, edges.get(h))
            if reached is not None and len(reached) == 2 and not (site in bd or h in bd):
                c = S("closed: case", "two-way in RC's receipt (graded after this lane's case additions)")
            elif h in approved:
                c = S("approved", "tools/infeasible_sites.json")
            else:
                table = CLASSES.get(body, {})
                c = table.get(h) or table.get("*")
                if c is None:
                    missing.append(f"{body} {h}")
                    continue
            row = dict(regress_class=letter, outcomes_reached=edges.get(site, edges.get(h)), **c)
            if site in bd or h in bd:
                row["beyond_domain"] = (bd.get(site) or bd.get(h))["reasons"]
            rows[h] = row
            counts[c["class"]] += 1
        if not rows:
            withheld["bodies_with_only_held_sites"] += 1
            continue
        out[body] = dict(sites=rows)
    if missing:
        raise SystemExit("unclassified sites: " + ", ".join(missing))
    doc = dict(schema="c3-strength-census/1", archive="libnet80211.a",
               archive_sha256="ce1d11b74e544258c206275be6176366a24528e53190dd8fa310f78436791290",
               lane="claude/n80-refresh", date="2026-12-21",
               scope="every one-way site of every libnet80211 entry with evidence_strength partial at main 90744c22 (80 bodies)",
               graded_at="main 90744c22 + the scan_profile_check case (tools/regress.py --case-edges on a build host; 80/80 accepted)",
               classes=VOCAB, counts=dict(sorted(counts.items())), total=sum(counts.values()) + withheld["sites"],
               withheld=dict(note="held (private); see coordinator. Counts only.", **withheld), bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
