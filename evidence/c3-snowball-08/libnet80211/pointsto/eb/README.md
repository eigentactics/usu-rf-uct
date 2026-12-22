<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Points-to lemmas for `esf_buf` (eb) and its TX descriptor (n80-pt-eb)

Lane: claude/n80-pt-eb, branched from claude/n80-pointsto (`ptsto.py`). Author: n80-pt-eb fan-out
agent, 2026-12-21. For independent review. Nothing here is in `tools/infeasible_sites.json`.

Archives (ESP-IDF v6.1.1, `components/esp_wifi/lib/esp32c3`, `components/esp_coex/lib/esp32c3`):
`libnet80211.a` ce1d11b7…36791290, `libpp.a` cc2a0cf5…b8c4b16333, plus libmesh, libespnow, libcore,
libsmartconfig, libwapi and libcoexist (all members). ROM: esp-rom-elfs 20260528
`esp32c3_rev3_rom.elf` and `esp32c3_rev101_rom.elf` (the default `CONFIG_ESP32C3_REV_MIN` is v0.3, so
both run a default build; rev0 does not).

## The objects

`esf_buf_alloc_dynamic` (libpp `esf_buf.o`, `.wifiextrairam.4`) is the only creator of TX/RX buffers
other than the four static type-5 buffers (`../../../../c3-snowball-07/strength/PROOF-esf-types.md`,
review 10). One allocation (`_malloc_internal`, slot 344, or `_wifi_malloc`, slot 360; size
`len + 100 + headroom`) holds four parts, which `ptsto.py --layout ebd=eb@0,lld@48,txd@60,buf@96`
models as sub-objects of one object `ebd`:

| Part | Bytes | Set up at |
|---|---|---|
| eb header | +0..+47 | +0xc4 `memset(eb, 0, 96)`; +0xe8 `eb+4 = eb+48`; +0x10a `eb+8 = eb+48`; +0xe0 `eb+16 = eb+96`; +0xde `eb+44 = eb+60`; +0x134 `eb+22` len; +0x138 `eb+26` type |
| lldesc (`lld`) | +48..+59 | +0x116 `lld+4 = buffer + headroom`; +0x132 word 0 size/length |
| TX descriptor (`txd`) | +60..+95 | +0x102 word 0 from the pool entry; +0x10e word 1 `\|= 15` |
| buffer (`buf`) | +96.. | +0xec memset of the headroom; +0x144 optional memcpy of the payload |

So for a dynamic eb, the fields the debt sites need are `ebd+4` (eb+4), `ebd+64` (desc word 1:
TID nibble, AC nibble, flags) and `ebd+76` (desc word 4, interface bit 19).

The type-5 buffers are static: `eb_space` (4 × 48, `.LANCHOR5`) and `eb_txdesc_space` (4 × 36,
`.LANCHOR6`), modelled as `eb5` and `txd5` with `--static-obj` (offsets modulo the stride).
`esf_buf_setup` .L124 sets `eb5+44 = &txd5[i]` and `eb5+26 = 5`; nothing sets `eb5+4`, which stays 0.

## Method

`ptsto.py` (the vap lane's flow-sensitive, field-sensitive provenance analysis) with this lane's
opt-in additions (`../CHANGES.md`):

- `--alloc 'ebd=344:*@esf_buf_alloc_dynamic' --alloc 'ebd=360:*@esf_buf_alloc_dynamic'`: the two
  allocation calls in the creator. They return the new object or NULL.
- `--layout`, `--static-obj` as above.
- `--rom-elf ROM --rom-bound rom_bound_wifi.txt`: the 143 libpp/libnet80211/libcoexist names the
  retail link binds to ROM (`nm` of the retail C3 diagnostic ELF: absolute symbols at 0x4000xxxx that
  name a function defined in the analysed archives). Their archive copies are dropped (the retail link
  discards them) and the ROM bodies are analysed instead, with every ROM function they call directly
  (156 functions in rev3, 158 in rev101). ROM addresses of ROM-DRAM objects get the names
  `esp32c3.rom.ld`/`esp32c3.rom.eco3.ld` give them, so a ROM load of `g_ic_ptr` and the archive's
  `net80211_data_ptr_init` store into it meet in one global. rom_equiv (rev3) classes 88 of the 143
  pairs `differs` and 30 `similar`, so the archive copies are not a proxy for ROM; that is why the ROM
  bodies themselves are analysed.
- Everything else (ESP-IDF, the application, ROM functions outside the closure) is outside the model:
  a tracked pointer passed to it escapes, and every load the model cannot attribute returns X | ESC.

Command (inputs extracted under ignored `local/`):

    ptsto.py --osi-arity osi.json \
      --alloc 'ebd=344:*@esf_buf_alloc_dynamic' --alloc 'ebd=360:*@esf_buf_alloc_dynamic' \
      --layout 'ebd=eb@0,lld@48,txd@60,buf@96' \
      --static-obj 'eb5=esf_buf.o:.LANCHOR5:48' --static-obj 'eb5=esf_buf.o:eb_space:48' \
      --static-obj 'txd5=esf_buf.o:.LANCHOR6:36' --static-obj 'txd5=esf_buf.o:eb_txdesc_space:36' \
      --rom-ld esp32c3.rom.ld --rom-ld esp32c3.rom.eco3.ld \
      [--rom-elf esp32c3_rev3_rom.elf --rom-bound rom_bound_wifi.txt] \
      --writes-out W.json  pp/*.o n80/*.o mesh/*.o espnow/*.o core/*.o smartconfig/*.o wapi/*.o coex/*.o
    eb/ebq.py W.json ebd:4:4 eb5:4:4 ebd:64:4 txd5:4:4 ebd:76:4 txd5:16:4 ebd:26:1 eb5:26:1

`osi.json` is `osi_arity.py $IDF_PATH`. Controls: `eb/controls-eb.sh` (below).

## Assumptions (each lemma rests on all of them)

- **A-SUB.** A pointer into one part of an eb stays in that part under arithmetic by an amount the
  model does not know. In particular a frame-buffer pointer (from `lld+4`, `eb+16`, a payload
  pointer) never reaches back into the eb header, the lldesc or the descriptor. A violation would be a
  buffer underflow in retail, a memory-safety bug and not an in-domain behaviour.
- **A-NULL.** A store to a constant address below 0x1000 writes nothing: PMP entry 0 makes
  [0, `SOC_DEBUG_LOW`) no-access and the bootloader locks it (`cpu_region_protect.c`). This only
  removes writes from the census; no branch site is decided by it.
- **A-LIVE.** No use after free or double ownership of an eb. A writer that the census attributes to
  the allocator's own initialisation runs on a fresh object before any other code can hold it. This is
  the residual that withdrew Lemma D (`../../../../c3-snowball-07/strength/ebdesc/PROOF-ebdesc.md`,
  "held (private)"): **a site whose proof needs more than this (an eb owned by two parties) stays held.**
- **A-EXT** (`--esc-keep-offsets`). Code outside the model (ESP-IDF's adapter and netif glue,
  FreeRTOS queues, lwIP, the application) copies eb, lldesc and descriptor pointers but never offsets
  them: the netif API passes the eb as an opaque `void *` handle, and queue sends copy message bytes.
  So an escaped `T(ebd, k)` comes back as `T(ebd, k)`, not as "anywhere in the object". Without this
  option every eb sub-object escapes at an unknown offset, and every store through a pointer loaded
  from untracked memory becomes a candidate writer of every field (the r4 flash run: 16,885 recorded
  writes after the first pass).
- **ROM closure.** ROM functions reached only through a ROM-internal data table or a computed address
  outside the analysed bodies are not in the closure. Calls through the RAM tables (`pp_wdev_funcs`,
  `net80211_funcs`, `g_osi_funcs_p`) go to the archive functions retail stores there, which are
  analysed.
- **Hardware.** The MAC is handed lldesc addresses only: TX through `mac_tx_set_plcp0` (libpp
  `hal_mac.o`: `lw a5,4(eb)` masked to 20 bits into PLCP0), RX through `wDev_AppendRxBlocks` (an lldesc
  chain linked through word 2). DMA write-back touches lldesc word 0 (`owner`, `eof`, `length`;
  `esp_rom_lldesc.h` `lldesc_t`) and RX buffer bytes. Neither the eb header nor the TX descriptor is an
  lldesc, so hardware never writes eb+4, desc word 1 or desc word 4.

## Controls

`eb/controls-eb.sh` assembles `c_eb.S` and `c_esc.S` and checks exact WRITE sets:

- positive: a header store at a known offset; a descriptor store through the pointer loaded from
  eb+44 (interior, loaded) and through `eb+60` (interior, computed); a `memcpy` into the descriptor
  (reported for both word 1 and word 4); a static `eb5` store through `eb_space + 48` (stride);
- negative: a store through `buffer + unknown` is **not** reported for eb+4 (A-SUB) but is for
  `ebd+100`; a store to `eb5+40` is not reported for `eb5+4`;
- escape: once the eb is passed to an undefined function, a store at +4 through a pointer loaded from
  untracked memory is reported for eb+4 (and, without A-EXT, for every other field too; with
  `--esc-keep-offsets` it is not reported for `ebd+100`).

`../controls/run.sh` (the vap lane's) still passes with the shared changes.

## The debt sites and what each lemma must say

**`ieee80211_encap_amsdu` +0xde** (`beqz a4`, `a4 = lw 4(s1)` at +0xd6; `s1 = *a0`). Needed lemma
L-EB4: *every store that can write `ebd+4` is `esf_buf_alloc_dynamic` +0xe8 (`eb+48`, non-NULL) or the
same function's +0xca memset of the fresh object before that store.* Plus three facts already
checked by hand:
- **Provenance of `s1`.** The body's only reference is `ieee80211_output_init` +0x2c, which stores it in
  `s_encap_amsdu_func`. The only loader of that slot in the archives is `ieee80211_output_process`
  +0x11a, which calls it with `a0 = sp+28`. That slot holds the eb returned by `ic_ebuf_alloc(…, 1)`
  (+0x144) or `ieee80211_wapi_alloc_tx_buf` (+0xfa, which also calls `ic_ebuf_alloc(…, 1)`), tested
  non-NULL at +0x104. In ROM, `rom_equiv.py users s_encap_amsdu_func` finds only ROM
  `ieee80211_output_process` (rev3 and rev101), which retail does not bind and the ROM closure does not
  reach.
- **Type.** A type-1 eb comes from `esf_buf_alloc_dynamic` or from list 1, which esf_buf_setup_static
  fills from the same creator (PROOF-esf-types). An `eb5` (eb+4 = 0) could reach list 1 only if its
  type byte +26 were rewritten; L-EB4 must therefore come with the census of `eb5+26` (only
  `esf_buf_setup` .L124, value 5, and `esf_buf_free_static`'s memset of a buffer it has popped).
- **Ownership.** `s1` is allocated by `ieee80211_output_process` in the same task and is not handed on
  until after the call (+0x124 onwards), so no other party holds it during the body (A-LIVE only).

**`ieee80211_tx_mgt_cb` +0x6a and +0x16e** (re-reads of descriptor word 4 bit 19, `lw a4,16(desc)`,
after +0x34 found it set). Needed lemma L-TXD16: the writers of `ebd+76` and `txd5+16`. Known writers
from the disassembly: ROM `ieee80211_set_tx_desc` (rev3 0x400449ee and 0x40044a08 `sw a5,16(a4)`
through `lw a4,44(s2)`; 0x40044a42 clears bit 16), `ieee80211_copy_eb_header` (archive copy: +0x22 copies bit 19
from the old eb's descriptor, +0x58 `memcpy(new desc, old desc, 36)`; retail binds the ROM body, which
the ROM runs analyse), the allocator memsets, and
`esf_buf_recycle` +0x48 `memset(desc, 0, 36)`. The window between the reads calls
`hostap_query_mac_in_list`, `hostap_del_mac_info_from_list`, `create_new_bss_for_sa_query_failed_sta`,
`offchan_*` and (through them) node teardown. **A proof also needs the eb in the callback to be
unreachable from every writer in that window and from other tasks.** That is an ownership claim about
the TX-completion path, which touches the pending-list material held under #287, so these two sites
stay **held (private); see coordinator**, whatever L-TXD16 says.

**Descriptor word 1 (`ebd+64`, `txd5+4`).** Lemma L-TXD4: its writers. The hand census in
sig6-verify (loads through +44 only) found `ieee80211_set_tx_desc`, `ppMapTxQueue` ×3,
`ieee80211_output_raw_process`, `public_send_action_ftm_req`/`_resp`,
`ieee80211_construct_action_vendor_spec`, `ppPrepareBarFrame`, `ppTxFragmentProc`, `ppReSendBar`,
`ppAssembleAMPDU`, `ppAMPDU2Normal`, `ppFillAMPDUBar`, `ieee80211_amsdu_send_check` and
`esf_buf_alloc`. It missed two block writers this lane found by reading: `ieee80211_copy_eb_header`
+0x58 (the 36-byte descriptor copy, ROM-bound) and `esf_buf_recycle` +0x48 (memset). The ptsto run
is what closes the census against interior pointers and copies. BAR paths (`ppPrepareBarFrame`,
`ppFillAMPDUBar`, `ppReSendBar`) are held per the brief.

## Status at handover

The full runs (archives + ROM rev3, archives + ROM rev101, with and without A-EXT) did not converge
within this lane's time. The flash-only run without A-EXT finished its first pass with ESC holding
every eb sub-object and 16,885 recorded writes; that is the imprecision A-EXT removes. **No lemma
above is claimed yet, and no PROOF file is written.** To finish:

    run/run.sh NAME --esc-keep-offsets --rom-elf esp32c3_rev3_rom.elf --rom-bound rom_bound_wifi.txt
    eb/ebq.py run/NAME.writes.json ebd:4:4 eb5:4:4 eb5:26:1 ebd:26:1 ebd:64:4 txd5:4:4 ebd:76:4 txd5:16:4

(the same for rev101), then classify each reported site. PyPy 3.11 (`uv python install pypy@3.11`)
runs ptsto.py unchanged and faster than CPython.
