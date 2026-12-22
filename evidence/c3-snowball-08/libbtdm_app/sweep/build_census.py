#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build libbtdm_app/sweep/census.json (bt-sweep, 2026-12-22): every one-way branch site of every
libbtdm_app.a ledger entry that is `partial`, classified with the rulings through 2026-12-22 (BT
domain, BT screens (i)-(iii) and the pointer screen, review 78's guarded-args rule, review 84's
constant-args class F). Same schema as libpp/sweep2 and libphy/sweep.

    python3 -B tools/regress.py --keys KEYS --receipts RC --case-edges CE --report R.json
    python3 -B tools/partial_classes.py RC --json PC.json
    python3 -B sitefacts.py LIBBTDM_APP_A PC.json RC FACTS.json      # local: holds instruction text
    python3 -B build_census.py PC.json RC FACTS.json > census.json

KEYS is every libbtdm_app.a ledger key (both spellings, archive sha256 2c503e2f...) with evidence_strength
partial at the base commit, minus held bodies (the untracked local/embargo/bt-sweep-held.json) and
bodies with a strength_hold (counted only).

The class of a site is decided mechanically, in this order:
1. approved in tools/infeasible_sites.json; two-way in the receipt (closed: case);
2. the body's terminal disposition is outside the default domain (tools/c3_dispositions.py):
   domain-excluded (ruling);
3. the tested value is evaluated over the screens' value sets. A register is evaluable when every
   definition reaching the site (FACTS) is one of: a constant; an incoming argument whose body screen
   (ii) constrains, with a constant at that register at every real call site; the return of a callee
   whose screen (i) result set is exact; a direct load of a screen (iii) field with a value set; any of
   these through the shifts, masks, extensions and immediate adds the facts list. If every value
   combination takes the arm(s) the in-domain cases took, the class is constant-args F (arguments),
   domain-excluded (screen i) or (screen iii). If some combination takes a missing arm, it is case debt.
4. an entry NULL test (beqz/bnez) of an argument that every real call site passes an address in:
   guarded-args (review 78);
5. a byte or half-word of an HCI command handler's parameter block (host bytes through
   esp_vhci_host_send_packet, in domain by the BT ruling of 2026-12-21): case debt;
6. otherwise analysis debt, with the missing premise named in `lemma`.
The build fails on any site no rule classifies, and on any receipt whose branch coverage differs from
the ledger's (except where KNOWN_REGRADE lists it)."""
import collections
import itertools
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RV = ROOT / "oracle/rv32"
sys.path.insert(0, str(ROOT / "tools"))
import c3_dispositions  # noqa: E402

sys.path.pop(0)

SHA = "2c503e2f86294f7284cec7c879abb2ad3d3c76252b27d85d682cb643880f08e7"
VOCAB = {
    "closed: case": "two-way in the regrade receipt through in-domain cases",
    "approved": "in tools/infeasible_sites.json (independently reviewed)",
    "case debt": "a value the screens admit (a real call site's constant, a callee's exact result, a host HCI "
                 "byte) takes the missing arm: an in-domain case through the existing generators would close it",
    "guarded-args (review 78)": "entry NULL test of an argument every real call site passes an address in; "
                                "needs a PROOF-*.md for independent review",
    "constant-args F (review 84)": "the tested register holds an argument every real call site passes as a "
                                   "constant (screen (ii)), and no such constant takes the missing arm; needs a "
                                   "PROOF-*.md for independent review (review 84's class F, BT callers)",
    "domain-excluded (screen i)": "the tested value is a callee's result, and no value of its exact result set "
                                  "(screen (i)) takes the missing arm; a proof for review would close it",
    "domain-excluded (screen iii)": "the tested value is a ROM-bound global field, and no value of its writer set "
                                    "(screen (iii), A-BTIFINIT) takes the missing arm",
    "domain-excluded (ruling)": "the body's terminal disposition puts it outside the default domain (cited)",
    "analysis debt": "no approved rule decides the site; `lemma` names the missing premise",
}
# Receipts that regrade higher than the ledger records (bt-strength 2026-12-21 saw the same three).
# The fully two-way bodies promoted after the coordinator's 2026-12-22 ruling (README).
PROMOTED = {"coex_schm_btdm_callback", "esp_ble_clear_all_rxerr_cnt", "llm_scan_check_mesh_adv_data", "r_hci_pack_bytes",
            "r_sch_prog_end_isr_handler", "r_sch_prog_rx_isr", "r_sch_prog_tx_isr"}
KNOWN_REGRADE = {"r_sch_prog_end_isr_handler", "r_sch_prog_rx_isr", "r_sch_prog_tx_isr"}
# PROOF-constant-args-bt.md (for independent review): the 16 class-F sites site_regs_bt.py checks.
PROOF = {("r_ke_event_callback_set", "0xe"), ("r_ke_event_callback_set", "0x4c"), ("r_ke_event_clear", "0xc"),
         ("r_ke_event_clear", "0x38"), ("r_ke_event_set", "0xc"), ("r_ke_event_set", "0x38"),
         ("r_llc_proc_err_ind", "0x2a"), ("r_llc_proc_get", "0x1c"), ("r_llc_proc_reg", "0x46"),
         ("r_llc_proc_timer_pause_set", "0x2e"), ("r_llc_proc_unreg", "0x42"),
         ("r_lld_con_activity_offset_compute", "0x54"), ("r_rw_crypto_aes_encrypt", "0x24"),
         ("r_rw_crypto_aes_result_handler", "0x36"), ("r_rwip_wlcoex_set", "0x12"), ("r_sch_slice_fg_remove", "0x24")}
# PROOF-guarded-args-bt.md (for independent review): 14 of the guarded-args sites.
GPROOF = {("lld_peer_rpa_to_id", "0x1a"), ("lld_peer_rpa_to_id", "0x1e"), ("lld_priv_rpa_res", "0x1c"),
          ("lld_wl_rpa_res", "0x12"), ("lld_wl_rpa_res", "0x16"), ("r_bt_rf_coex_cfg_set", "0x10"),
          ("r_bt_rtp_apply_rule_cs_idx", "0x2a"), ("r_co_list_extract_after", "0x10"),
          ("r_co_list_extract_sublist", "0x10"), ("r_co_util_read_array_size", "0x8"),
          ("r_lld_con_evt_sd_evt_time_get", "0x40"), ("r_lld_con_evt_sd_evt_time_get", "0x4a"),
          ("rw_crypto_aes_encrypt_sync", "0x26"), ("rw_crypto_aes_encrypt_sync", "0x28")}
HCI = re.compile(r"(^|_)hci_.*_cmd_handler$|_cmd_handler$")
MASK = 0xFFFFFFFF


def u32(x):
    return x & MASK


def s32(x):
    x &= MASK
    return x - (1 << 32) if x & 0x80000000 else x


def apply(op, imm, v):
    if op == "andi":
        return u32(v & int(imm, 0))
    if op == "ori":
        return u32(v | int(imm, 0))
    if op == "xori":
        return u32(v ^ int(imm, 0))
    if op == "addi":
        return u32(v + int(imm, 0))
    if op == "slli":
        return u32(v << int(imm, 0))
    if op == "srli":
        return u32(v) >> int(imm, 0)
    if op == "srai":
        return u32(s32(v) >> int(imm, 0))
    if op == "zext.b":
        return v & 0xFF
    if op == "zext.h":
        return v & 0xFFFF
    if op == "sext.b":
        return u32((v & 0xFF) - ((v & 0x80) << 1))
    if op == "sext.h":
        return u32((v & 0xFFFF) - ((v & 0x8000) << 1))
    if op == "seqz":
        return int(v == 0)
    if op == "snez":
        return int(v != 0)
    if op == "neg":
        return u32(-v)
    if op == "not":
        return u32(~v)
    raise KeyError(op)


class Ctx:
    def __init__(self):
        self.callers = json.load(open(RV / "btdm_caller_args.json"))["bodies"]
        self.rets = json.load(open(RV / "btdm_stub_returns.json"))["exact"]
        gw = json.load(open(RV / "btdm_global_writers.json"))
        self.gobj = gw["objects"]
        self.gloads = gw["loads"]
        self.uncoupled = {tuple(p) for p in json.load(open(RV / "btdm_stub_coupling.json"))["uncoupled_pairs"]}
        self.gsym = {}
        for addr, o in self.gobj.items():
            for n in o.get("names", []) + ([o["name"]] if o.get("name") else []):
                self.gsym[n] = addr


def arg_values(ctx, body, reg):
    """Screen (ii): the set of constants every real call site passes in reg, or (None, why)."""
    c = ctx.callers.get(body)
    if c is None:
        return None, "body not in screen (ii)'s table"
    if c.get("unconstrained"):
        return None, "screen (ii) leaves the callers unconstrained: " + "; ".join(c["unconstrained"])
    i = int(reg[1])
    vals, addr = set(), 0
    for site in c["sites"]:
        v = site[i]
        if v is None:
            return None, f"a real call site passes a non-constant {reg}"
        for x in v:
            if x == "addr":
                addr += 1
            else:
                vals.add(u32(int(x)))
    if addr:
        return ("addr", addr == len(c["sites"]) and not vals), "a call site passes an address"
    return vals, None


def global_values(ctx, sym, off, width):
    addr = ctx.gsym.get(sym)
    if addr is None:
        return None, f"{sym} is not a screen (iii) object"
    f = ctx.gobj[addr]["fields"].get(f"{off}:{width}")
    if f is None or "values" not in f:
        return None, f"{sym}+{off}: " + (f or {}).get("unconstrained", "field not in screen (iii)")
    return {u32(int(x)) for x in f["values"]}, None


TRANS = re.compile(r"^(andi|ori|xori|addi|slli|srli|srai|zext\.b|zext\.h|sext\.b|sext\.h|seqz|snez|neg|not)"
                   r"(?: (\S+))?\((.*)\)$")


def values(ctx, body, p):
    """(set of u32 values, source kind, why-not). p is one provenance string."""
    if p.startswith("join(") and p.endswith(")"):
        parts, depth, cur = [], 0, ""
        for ch in p[5:-1]:
            depth += ch == "("
            depth -= ch == ")"
            if depth == 0 and cur.endswith(" |") and ch == " ":
                parts.append(cur[:-2])
                cur = ""
                continue
            cur += ch
        parts.append(cur)
        acc, kinds = set(), set()
        for q in parts:
            vs, kind, why = values(ctx, body, q.strip())
            kinds.add(kind)
            if vs is None or vs == "addr":
                return None, kind, why
            acc |= vs
        k = next((k for k in ("arg", "ret", "global") if k in kinds), "const")
        return acc, k, None
    m = TRANS.match(p)
    if m:
        vs, kind, why = values(ctx, body, m.group(3))
        if vs is None or vs == "addr":
            return None, kind, why
        return {apply(m.group(1), m.group(2), v) for v in vs}, kind, None
    if re.fullmatch(r"const -?\d+", p):
        return {u32(int(p[6:]))}, "const", None
    m = re.fullmatch(r"arg:(a[0-7])", p)
    if m:
        vs, why = arg_values(ctx, body, m.group(1))
        if isinstance(vs, tuple):
            return None, "arg-addr" if vs[1] else "arg", why
        return vs, "arg", why
    m = re.fullmatch(r"ret\((?:\*slot:)?(\w+)\)", p)
    if m:
        n = m.group(1)
        if n in ctx.rets:
            return {u32(int(x)) for x in ctx.rets[n]}, "ret", None
        return None, "ret", f"{n}'s result set is not exact (screen (i))"
    m = re.fullmatch(r"(lw|lhu|lbu|lh|lb) &(\w+)(?:\+0x([0-9a-f]+))?", p)
    if m:
        width = {"lw": 4, "lhu": 2, "lh": 2, "lbu": 1, "lb": 1}[m.group(1)]
        vs, why = global_values(ctx, m.group(2), int(m.group(3) or "0", 16), width)
        return vs, "global", why
    m = re.fullmatch(r"(lw|lhu|lbu|lh|lb) (-?\d+)\(&(\w+)(?:\+0x([0-9a-f]+))?\)", p)
    if m:
        width = {"lw": 4, "lhu": 2, "lh": 2, "lbu": 1, "lb": 1}[m.group(1)]
        vs, why = global_values(ctx, m.group(3), int(m.group(2)) + int(m.group(4) or "0", 16), width)
        return vs, "global", why
    return None, "other", None


def taken(mn, a, b, fall, tgt):
    sa, sb = s32(a), s32(b)
    t = {"beq": a == b, "bne": a != b, "blt": sa < sb, "bge": sa >= sb, "bltu": a < b, "bgeu": a >= b,
         "bgt": sa > sb, "ble": sa <= sb, "bgtu": a > b, "bleu": a <= b}[mn]
    return tgt if t else fall


def norm(mn, regs):
    """beqz r -> beq r,zero etc.; returns (mn, [r1, r2])."""
    z = {"beqz": ("beq", 0), "bnez": ("bne", 0), "blez": ("bge", 1), "bgez": ("bge", 0), "bltz": ("blt", 0),
         "bgtz": ("blt", 1)}
    if mn in z:
        op, pos = z[mn]
        return (op, ["zero", regs[0]]) if pos else (op, [regs[0], "zero"])
    return mn, list(regs)


def lemma_for(provs, letter, body):
    s = " ".join(provs)
    if letter == "n":
        return "unreached block: no case reaches the site; reach first, then reclassify"
    if "g_bt_plf_log_level" in s:
        return "g_bt_plf_log_level writers (strength/writers-g_bt_plf_log_level.json: a value-3 writer; " \
               "&sdk_cfg_priv_opts escapes)"
    if "sdk_cfg_priv_opts" in s or "plf_slot_208" in s:
        return "sdk_cfg_priv_opts fields (escaped object; screen (iii) unconstrained): writer census"
    if re.search(r"btdm_env_p|p_llm_env|bt_rf_coex_hooks_p|r_osi_funcs_p|_env\b", s):
        return "heap or table object behind a ROM-bound pointer: points-to / writer census"
    if "ret(" in s:
        return "callee result not exact in screen (i), or a field of a returned object: callee result census"
    if "arg:" in s:
        if letter == "a":
            return "assert arm on a caller-supplied value: caller census (screen (ii) does not fix it)"
        return "caller-supplied value screen (ii) does not fix (unconstrained callers, a non-constant site, or a " \
               "field behind the argument): caller / pointer-field census"
    if "entry:sp" in s:
        return "stack object filled by a callee or caller frame: frame census"
    if "computed" in s or "join(" in s:
        return "computed or merged value: value-range analysis"
    return "heap field: points-to lemma"


def classify(ctx, body, s, x):
    letter = x["letter"]
    mn, regs = x["mn"], [r for r in x["regs"]]
    missing = set(x["missing"])
    if x.get("beyond"):
        missing |= {int(o, 16) for o in x["beyond"]["outcomes"]}
    inarms = set(x["seen"]) - missing
    provs = [q for r in regs if r != "zero" for q in x["prov"].get(r, [])]
    op, rr = norm(mn, regs)
    sets, kinds, whys = [], set(), []
    for r in rr:
        if r == "zero":
            sets.append({0})
            continue
        ps = x["prov"].get(r, [])
        acc = set()
        for p in ps:
            vs, kind, why = values(ctx, body, p)
            kinds.add(kind)
            if why:
                whys.append(why)
            if vs is None:
                acc = None
                break
            acc |= vs
        sets.append(acc if ps else None)
    if all(v is not None for v in sets) and (kinds & {"arg", "ret", "global"}) and len(sets[0]) * len(sets[1]) <= 4096:
        outs = {taken(op, a, b, x["fall"], x["target"]) for a, b in itertools.product(*sets)}
        src = "arg" if "arg" in kinds else "ret" if "ret" in kinds else "global"
        if outs & missing:
            ex = next((a, b) for a, b in itertools.product(*sets) if taken(op, a, b, x["fall"], x["target"]) in missing)
            note = (f"the screen-admitted value(s) {ex[0]:#x}/{ex[1]:#x} ({src}) take the missing arm; "
                    "a case with them on a path to the site would close it")
            if src == "ret":
                callee = next((m.group(1) for q in provs for m in [re.search(r"ret\((?:\*slot:)?(\w+)\)", q)] if m), None)
                if (body, callee) in ctx.uncoupled:
                    note += f"; {callee} is uncoupled (twinnable)"
                else:
                    note += (f"; {callee} is coupled (2026-12-22 coupling ruling): the case must make its result "
                             "consistent with the state it reads (a fixture hook computing it, or the ROM read-set census)")
            return "case debt", note, None
        if not outs <= inarms and not (outs <= set(x["seen"])):
            pass
        if src == "arg":
            if (body, s) in PROOF:
                return ("constant-args F (review 84)", "every real call site passes a constant that takes the in-domain "
                        "arm (screen (ii)); PROOF-constant-args-bt.md, for independent review", None)
            plain = all(re.fullmatch(r"arg:a[0-7]|const -?\d+", q) for q in provs)
            return ("constant-args F (review 84)", "every real call site passes a constant that takes the in-domain "
                    "arm (screen (ii)); not in PROOF-constant-args-bt.md: " +
                    ("not attempted here" if plain else "the tested value is a shift, mask or offset of the argument"), None)
        if src == "ret":
            return "domain-excluded (screen i)", "every value of the callee's exact result set takes the in-domain arm", None
        return "domain-excluded (screen iii)", "every value of the field's writer set takes the in-domain arm", None
    if mn in ("beqz", "bnez") and "arg-addr" in kinds and len(provs) == 1:
        note = "every real call site passes an address in the tested argument (screen (ii))"
        if (body, s) in GPROOF:
            note += "; PROOF-guarded-args-bt.md (stack slots or defined objects, addr_args.py), for independent review"
        else:
            note += "; not in PROOF-guarded-args-bt.md: no in-domain case reaches the site (needs a case first)"
        return "guarded-args (review 78)", note, None
    if HCI.search(body) and any(re.search(r"\b(lbu|lhu|lb|lh) \d+\(arg:a0\)", p) for p in provs) and letter != "a":
        return "case debt", "HCI command parameter byte (host bytes through esp_vhci_host_send_packet; BT ruling 2026-12-21)", None
    lemma = lemma_for(provs, letter, body)
    if letter == "a":
        lemma = "assert arm: hang-outcome grading or an infeasibility proof; " + lemma
    return "analysis debt", "; ".join(sorted(set(whys)))[:300] or "no screen fixes the tested value", lemma


def main():
    pc = json.load(open(sys.argv[1]))["bodies"]
    rcdir = Path(sys.argv[2])
    facts = json.load(open(sys.argv[3]))
    inf = json.load(open(ROOT / "tools/infeasible_sites.json"))["sites"]
    ledger = json.load(open(ROOT / "ledger/esp32c3.json"))
    entries = ledger["entries"]
    not_default = c3_dispositions.not_default_keys(ledger)
    ctx = Ctx()
    out, counts, bodies_per, missing_cls = {}, collections.Counter(), collections.defaultdict(set), []
    scope = collections.Counter()
    twoway = []
    for body in sorted(pc):
        e = entries[body]
        approved_now = {hex(int(r["site"], 16)) for r in inf.get(body, []) if "libbtdm_app" in r.get("archive", "")}
        partial = e.get("evidence_strength") == "partial" or (e.get("evidence_strength") == "strong" and (
            body in PROMOTED or {hex(int(x, 16)) for x in pc[body]["sites"]} <= approved_now))
        if e.get("archive_sha256") != SHA or not partial or e.get("strength_hold"):
            missing_cls.append(f"{body}: not an unheld partial libbtdm_app.a entry")
            continue
        rc = json.load(open(rcdir / f"{body}.json"))
        edges, bd = rc["conditional_branch_edges"], rc.get("beyond_domain_sites") or {}
        both = sum(1 for k, v in edges.items() if len(v) == 2 and k not in bd)
        if f"{both}/{len(edges)}" != e.get("branch_coverage") and body not in KNOWN_REGRADE:
            missing_cls.append(f"{body}: receipt {both}/{len(edges)} != ledger {e.get('branch_coverage')}")
        approved = {hex(int(r["site"], 16)): r for r in inf.get(body, []) if "libbtdm_app" in r.get("archive", "")}
        col = "not in the default domain" if body in not_default else "in-domain caller"
        scope[col] += 1
        rows = {}
        for site, letter in sorted(pc[body]["sites"].items(), key=lambda kv: int(kv[0], 16)):
            h = hex(int(site, 16))
            x = facts[body]["sites"][site]
            reached = edges.get(site, edges.get(h))
            lemma = None
            if h in approved:
                c, note = "approved", f"tools/infeasible_sites.json ({approved[h].get('reviewer')})"
            elif reached is not None and len(reached) == 2 and not (site in bd or h in bd):
                c, note = "closed: case", "two-way in the receipt"
            elif body in not_default:
                c, note = "domain-excluded (ruling)", ("terminal disposition outside the default domain "
                                                       "(tools/c3_dispositions.py; README 'Not in the default domain')")
            elif x.get("kind") == "not-in-body":
                missing_cls.append(f"{body} {h}: site not in the body's listing")
                continue
            else:
                c, note, lemma = classify(ctx, body, h, x)
                if c == "case debt" and x.get("beyond"):
                    note += ("; the cases that reached the arm were labelled (beyond_domain), so an in-domain case "
                             "also needs those inputs in their screened sets")
            row = dict(regress_class=letter, outcomes_reached=reached, **{"class": c, "note": note})
            if lemma:
                row["lemma"] = lemma
            if site in bd or h in bd:
                row["beyond_domain"] = (bd.get(site) or bd.get(h))["reasons"][:3]
            rows[h] = row
            counts[c] += 1
            bodies_per[c].add(body)
        if not rows:
            twoway.append(body)
            continue
        out[body] = dict(readme_column=col, coverage=e.get("coverage"), runs_from=e.get("runs_from", "flash"),
                         branch_coverage=e.get("branch_coverage"), receipt=f"{both}/{len(edges)}", sites=rows)
    if missing_cls:
        raise SystemExit("unclassified or inconsistent: " + ", ".join(missing_cls[:20]))
    held = json.load(open(ROOT / "local/embargo/bt-sweep-held.json"))
    hold_n = sum(1 for k, e in entries.items() if e.get("archive_sha256") == SHA and
                 e.get("evidence_strength") == "partial" and e.get("strength_hold"))
    doc = dict(schema="c3-strength-census/1", archive="libbtdm_app.a (both ledger spellings)", archive_sha256=SHA,
               lane="claude/bt-sweep", date="2026-12-22",
               scope=(f"every one-way site of every libbtdm_app.a entry with evidence_strength partial at the base "
                      f"commit ({len(pc)} bodies); held bodies and strength_hold bodies as counts"),
               bodies_by_readme_column=dict(sorted(scope.items())), classes=VOCAB,
               counts={c: dict(sites=n, bodies=len(bodies_per[c])) for c, n in sorted(counts.items())},
               total_sites=sum(counts.values()),
               held=dict(note="held (private); see coordinator. Counts only.", bodies=len(held["held_bodies"])),
               strength_hold=dict(note="bodies with a strength_hold (held domain check or audit holds). Counts only.",
                                  bodies=hold_n),
               two_way_bodies=dict(
                   note=("no one-way site in the receipt; kept partial until the BT domain screen is complete "
                         "(2026-12-21 BT strength ruling) at the base commit; promoted to strong after the coordinator's "
                         "2026-12-22 ruling, each arm having a screen-unlabelled witness (README). Receipts that regrade "
                         "above the ledger at the base: " + ", ".join(
                             sorted(b for b in twoway if b in KNOWN_REGRADE))),
                   bodies=sorted(twoway)),
               bodies=out)
    json.dump(doc, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
