# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Per-body caller-domain screen (audit A-1222-full): label fixture cases whose arguments, or fields
reached through pointer arguments, lie outside what the body's real callers pass, and append
in-domain cases that the screened body still needs.

targets.cases() applies it to every graded case stream, after the domain_overrides.json labels and
before grading (base_only streams, which searched pools diff against, are left alone, so stored
pool diffs keep their base indices). A rule is a function (args, memory, arena) -> reason or None;
it only ever adds a label to a case that has none, never removes one. EXTRA cases run after every
other case of the body, so no existing index moves.

Each reason names the evidence: a proof for review (evidence/c3-snowball-08/audit-a1222-full/) or
the ruling that puts the value out of domain. Until such a proof is reviewed, the arm the labelled
cases alone reached stays one-way and the body is partial (ledger_sync).
"""
from struct import pack

import domain_label

EV = "evidence/c3-snowball-08/audit-a1222-full"


def _u8(memory, arena, address):
    off = address - arena
    if not 0 <= off < len(memory):
        return None
    return memory[off]


def _u32(memory, arena, address):
    off = address - arena
    if not 0 <= off <= len(memory) - 4:
        return None
    return int.from_bytes(bytes(memory[off:off + 4]), "little")


def _null_arg(index, why):
    def rule(args, memory, arena):
        if len(args) > index and args[index] == 0:
            return why
        return None
    return rule


def _mt_send_cb(args, memory, arena):
    if args and args[0] == 0:
        return (f"eb NULL: mt_send_cb's only invoker (ppProcTxCallback, pp tx-callback slot 7) passes the "
                f"eb ppProcTxDone tested non-NULL ({EV}/libespnow/PROOF-mt_send_cb-0x24.md)")
    if args and _u32(memory, arena, args[0] + 44) == 0:
        return ("eb+44 (TX descriptor) NULL: not shown for an eb the TX-done path delivers "
                f"(debt, {EV}/README.md)")
    return None


def _mt_set_lmk(args, memory, arena):
    # The default table's aes_128_encrypt (aes_128_cbc_encrypt) returns 0 or -1; a fixture result
    # outside that set is labelled, and _mt_set_lmk_extra adds the -1 twin. (Peer-interface cases
    # are labelled in domain_overrides.json: held (private); see coordinator.)
    import wave48_callbacks as w48
    v = _u32(memory, arena, w48.RET_MAP["mt_fp_16"])
    if v not in (None, 0, 0xffffffff) and v >> 16 not in w48.MODEL_TAGS:
        return f"mt_fp_16 (aes_128_encrypt) result {v:#x} is not one the callee returns (A-1222-full)"
    return None


def _mt_set_lmk_extra(arena, seen):
    import wave48_callbacks as w48
    out = []
    for args, memory in seen:
        why = domain_label.reason_of(memory)
        if why and why.startswith("mt_fp_16 (aes_128_encrypt) result"):
            raw = bytearray(memory)
            o = w48.RET_MAP["mt_fp_16"] - arena
            raw[o:o + 4] = pack("<I", 0xffffffff)
            out.append((args, _like(memory, raw)))
    return out


# libwapi (wave47 fixture: gWapiSm at arena + 0x2004, the state machine at arena + 0x2400).
W47_GWAPI = 0x2004
W47_SM = 0x2400
# wapi_sm_set_param is the only writer of sm+372 (pairwise) and sm+376 (group); its only caller,
# wapi_parse_wapi_ie, passes wapi_sm_parse_wapi_ie's outputs: an OR of
# wapi_selector_to_bitfield results ({0, 1, 1024}) for the pairwise suites, one such result for
# the group suite, or the parser's defaults (1024, 1024).
WAPI_PAIRWISE = frozenset({0, 1, 1024, 1025})
WAPI_GROUP = frozenset({0, 1, 1024})
# The shortest IE the real wapi_sm_parse_wapi_ie accepts (returns 0 with its defaults: out =
# {4, pairwise 1024, group 1024, AKM 0x1000}): element 68, length 2, version 1, len = 4
# (wapi_sm_parse_wapi_ie +0x66..+0x8c, then +0xb2 bge to +0x19c and +0x216).
WAPI_MIN_IE = bytes.fromhex("44020100")


def _w47_ret(memory, arena, callee):
    import wave47_callbacks as w47
    return _u32(memory, arena, w47.RET_MAP[callee])


def _wapi_neg_complete(args, memory, arena):
    if not args or not args[0]:
        return None
    pw, grp = _u32(memory, arena, args[0] + 372), _u32(memory, arena, args[0] + 376)
    if pw is not None and pw not in WAPI_PAIRWISE:
        return (f"sm+372 (pairwise) {pw:#x}: its only writer, wapi_sm_set_param, stores "
                "{0, 1, 1024, 1025} (A-1222-full; fixture fill pattern)")
    if grp is not None and grp not in WAPI_GROUP:
        return (f"sm+376 (group) {grp:#x}: its only writer, wapi_sm_set_param, stores "
                "{0, 1, 1024} (A-1222-full; fixture fill pattern)")
    return None


def _wapi_neg_complete_extra(arena, seen):
    # The (pairwise, group) pairs an AP's WAPI IE can produce that the own-block cases miss.
    for args, memory in seen:
        if args[0] == arena + W47_SM and not domain_label.reason_of(memory):
            break
    else:
        return []
    out = []
    for pw, grp in ((0, 1024), (1025, 1024), (1024, 0)):
        raw = bytearray(memory)
        off = args[0] + 372 - arena
        raw[off:off + 8] = pack("<II", pw, grp)
        out.append((args, _like(memory, raw)))
    return out


def _wapi_parse_ie(args, memory, arena):
    r = _w47_ret(memory, arena, "wapi_sm_parse_wapi_ie")
    off = args[0] - arena if args and args[0] else -1
    valid = (len(args) > 1 and args[1] == 4 and 0 <= off <= len(memory) - 4
             and bytes(memory[off:off + 4]) == WAPI_MIN_IE)
    if r == 0 and not valid:
        return ("wapi_sm_parse_wapi_ie result 0 on an IE it rejects (fixture fill or length): "
                "the 2026-12-19 consistency rule (A-1222-full)")
    if r == 0xffffffff and valid:
        return "wapi_sm_parse_wapi_ie result -1 on an IE it accepts (A-1222-full)"
    return None


def _wapi_parse_ie_extra(arena, seen):
    # The minimal valid IE with the parser's result (0) and outputs, gWapiSm set and cleared
    # (wapi_sm_deinit clears gWapiSm before ieee80211_unregister_wapi_cb).
    import wave47_callbacks as w47
    args, memory = seen[0]
    out = []
    for gw in (arena + W47_SM, 0):
        raw = bytearray(memory)
        ie, res = args[0] - arena, args[2] - arena
        raw[ie:ie + 4] = WAPI_MIN_IE
        raw[res:res + 16] = pack("<IIII", 4, 1024, 1024, 0x1000)
        for callee, value in (("wapi_sm_parse_wapi_ie", 0), ("wapi_sm_set_param", 0)):
            o = w47.RET_MAP[callee] - arena
            raw[o:o + 4] = pack("<I", value)
        raw[W47_GWAPI:W47_GWAPI + 4] = pack("<I", gw)
        out.append(((args[0], 4, args[2]), _like(memory, raw)))
    return out


def _wapi_assoc_ok(memory, arena):
    sm = _u32(memory, arena, arena + W47_GWAPI)
    if not sm:
        return False
    words = [_u32(memory, arena, sm + o) for o in (372, 376, 380)]
    return words[0] == 1024 and words[1] == 1024 and words[2] in (0x1000, 0x2000)


def _wapi_set_assoc(args, memory, arena):
    # wapi_sm_set_assoc_wapi_ie_default returns 0 only for a set gWapiSm whose pairwise and group
    # are 1024 and whose AKM is 0x1000 or 0x2000 (+0x12, +0x6e..+0xae; else -1 or an assert hang).
    r = _w47_ret(memory, arena, "wapi_sm_set_assoc_wapi_ie_default")
    if r == 0 and not _wapi_assoc_ok(memory, arena):
        return ("wapi_sm_set_assoc_wapi_ie_default result 0 with a gWapiSm state it rejects: the "
                "2026-12-19 consistency rule (A-1222-full)")
    return None


def _wapi_set_assoc_extra(arena, seen):
    import wave47_callbacks as w47
    for args, memory in seen:
        if args and args[0]:
            break
    else:
        return []
    out = []
    for akm in (0x2000, 0x1000):
        raw = bytearray(memory)
        raw[W47_GWAPI:W47_GWAPI + 4] = pack("<I", arena + W47_SM)
        raw[W47_SM + 372:W47_SM + 384] = pack("<III", 1024, 1024, akm)
        o = w47.RET_MAP["wapi_sm_set_assoc_wapi_ie_default"] - arena
        raw[o:o + 4] = pack("<I", 0)
        out.append((args, _like(memory, raw)))
    return out


def _like(memory, raw):
    """raw as a case memory of memory's type, with its extras but without a label."""
    if type(memory) in (bytes, bytearray):
        return bytes(raw)
    twin = type(memory)(bytes(raw))
    twin.__dict__.update({k: v for k, v in getattr(memory, "__dict__", {}).items() if k != domain_label.KEY})
    return twin


def _hal_crypto_gcmp(args, memory, arena):
    alg = _u8(memory, arena, args[3] + 1) if len(args) > 3 and args[3] else None
    if alg == 9:
        return ("algorithm 9 (GCMP): only CONFIG_ESP_WIFI_GCMP_SUPPORT (default n) produces it; "
                f"non-default Kconfig values are out of domain (2026-12-22; {EV}/libpp/PROOF-hal_crypto_set_key_entry-gcmp.md)")
    return None


def _hal_crypto_extra(arena, seen):
    # A CCMP key at a hardware entry above 3 (0xe6 -> 0xec without GCMP) and the WEP-104 case
    # with its real 13-byte key: both from the first aligned WEP-104 case.
    for args, memory in seen:
        if (len(args) > 3 and not args[1] & 3 and not domain_label.reason_of(memory)
                and _u8(memory, arena, args[3] + 1) == 5):
            break
    else:
        return []
    out = []
    for idx, klen, alg in ((5, 16, 3), (4, 16, 2), (args[0], 13, 5)):
        raw = bytearray(memory)
        raw[args[3] + 1 - arena] = alg
        out.append(((idx, args[1], klen, args[3]), _like(memory, raw)))
    return out


# lmacSetTxFrame (wave39 fixture: the TX descriptor's word1 at arena + 0x1304). Its low byte is
# TID (bits 0..3) and AC (bits 4..7); ieee80211_set_tx_desc maps TID 0/3 -> AC 2, 1/2 -> AC 3,
# 4/5 -> AC 1, every other TID -> AC 0, and the other writers store TID 15 or 7 with AC 0
# (evidence/c3-snowball-07/strength/audit-A.md, "TX descriptor word1").
def _tid_ac(tid):
    return {0: 2, 3: 2, 1: 3, 2: 3, 4: 1, 5: 1}.get(tid, 0)


TX_WORD1_OK = frozenset((_tid_ac(t) << 4) | t for t in range(16))


def _lmac_word1(args, memory, arena):
    b = _u8(memory, arena, arena + 0x1304)
    if b is not None and b not in TX_WORD1_OK:
        return (f"TX descriptor word1 byte {b:#04x}: TID {b & 15} with AC {b >> 4}, a pair no writer stores "
                "(2026-12-19 consistency rule; A-1222-full)")
    return None


def _lmac_word1_twins(arena, seen):
    # Each case labelled only for its word1 byte, again with the AC its TID maps to: the in-domain
    # twin (2026-12-22 ruling: label the AC 8 cases and rely on valid-word1 twins).
    out = []
    for args, memory in seen:
        why = domain_label.reason_of(memory)
        if why and why.startswith("TX descriptor word1 byte"):
            raw = bytearray(memory)
            off = 0x1304
            tid = raw[off] & 15
            raw[off] = (_tid_ac(tid) << 4) | tid
            out.append((args, _like(memory, raw)))
    return out


RULES = {
    "mt_get_peer_info": _null_arg(0, "mac NULL: both callers pass a non-NULL address "
                                     f"({EV}/libespnow/PROOF-mt_get_peer_info-0x8.md)"),
    "mt_send": _null_arg(0, "destination NULL: both esp_now_send call sites pass a non-NULL address "
                            f"({EV}/libespnow/PROOF-mt_send-0xe.md)"),
    "mt_send_cb": _mt_send_cb,
    "mt_set_lmk": _mt_set_lmk,
    "lmacSetTxFrame": _lmac_word1,
    "wapi_supplicant_key_neg_complete": _wapi_neg_complete,
    "wapi_parse_wapi_ie": _wapi_parse_ie,
    "wapi_set_assoc_wapi_ie": _wapi_set_assoc,
    "hal_crypto_set_key_entry": _hal_crypto_gcmp,
}

# name -> function(arena, cases) -> [(args, memory)]: in-domain cases built from the body's
# (already labelled) case list, appended last.
EXTRA = {
    "wapi_supplicant_key_neg_complete": _wapi_neg_complete_extra,
    "wapi_parse_wapi_ie": _wapi_parse_ie_extra,
    "wapi_set_assoc_wapi_ie": _wapi_set_assoc_extra,
    "hal_crypto_set_key_entry": _hal_crypto_extra,
    "mt_set_lmk": _mt_set_lmk_extra,
    "lmacSetTxFrame": _lmac_word1_twins,
}


def apply(name, arena, stream):
    rule = RULES.get(name)
    extra = EXTRA.get(name)
    if rule is None and extra is None:
        yield from stream
        return
    seen = []
    for args, memory in stream:
        if rule is not None and not domain_label.reason_of(memory):
            why = rule(args, memory, arena)
            if why:
                memory = domain_label.label(memory, why)
        seen.append((args, memory))
        yield args, memory
    if extra is not None:
        yield from extra(arena, seen)

