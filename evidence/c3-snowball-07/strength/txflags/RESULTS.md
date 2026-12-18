<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# TX descriptor word 0: who sets the flags `ppProcessLifeTime` tests

C3 snowball 07, 2026-12-18. These are settled facts, not a site proof: `ppProcessLifeTime` 0x78 and
0x8e stay open (`OPEN-0x78-0x8e.md`).

The flags are bits of word 0 of the TX descriptor (`eb+44`): bit 5 (0x20), `TX_DISCARD` (0x10000),
`PREFIXED` (0x40000) and `AMPDU` (0x400000).

## Scan

`word0_writers.py` lists every store to word 0 through a register loaded by `lw …,44(…)`, classified
by how the stored value was built:
- `RMW` with its OR and AND masks;
- `CONST`;
- `OTHER`;
- `BYTE`.

It covers the flash Wi-Fi archives (libpp, libnet80211, libespnow, libmesh, libwapi, libsmartconfig,
libcore, libcoexist) and ROM rev0, rev3 and rev101. Output: `word0-writers.tsv`, 141 rows. It is a
linear scan, so tags carry over fall-through and caller-saved tags are reset at calls. Listings are
not shipped; regenerate them with `objdump -dr --no-show-raw-insn` of the pinned archives and ROM
ELFs.

## Settled results

1. **Read-modify-writes that set a flag.**
   - bit 5: `ieee80211_pm_tx_null_process` 0x8c; `ampdu_dispatch` 0x3c (receive path, flash and ROM).
   - `TX_DISCARD`: `offchan_txop_start` 0xbe.
   - `PREFIXED`: `ieee80211_encap_esfbuf` 0x2de (and the ROM rev101 copy).
   - `AMPDU`: `ppAssembleAMPDU`, `ppResortTxAMPDU`, `ppDirectRecycleAmpdu`, `ppRecycleAmpdu`
     (flash and ROM).
2. **`ieee80211_set_tx_desc` ORs its `a3` argument into word 0** (flash 0x6e/0x70; ROM, which retail
   binds, rev0 0x400441fc/0x40044206). Every caller's `a3`:

   | `a3` | Callers | Flags set |
   |---|---|---|
   | 0 | `ht_action_output`, `wifi_send_mgmt_frame`, `ieee80211_send_sa_query`, `ieee80211_send_mgmt`, `cnx_obss_scan_done_cb` | none |
   | 2 | `ieee80211_public_action_send_mesh_awake` | none |
   | 8 | `ieee80211_send_nulldata`, `ieee80211_encap_esfbuf`, `ieee80211_encap_null_data` | none |
   | 16 | `ieee80211_send_proberesp`, `ieee80211_send_deauth_no_bss`, `ieee80211_beacon_alloc` | none |
   | 0x30 | `ieee80211_send_probereq` | **bit 5**, on a probe request (fc 0x40) |
   | 0x14412 | `offchan_txop_start` | **`TX_DISCARD`** |

   ROM `ieee80211_set_tx_desc` is reached only through its vector.
3. **The other whole-word stores** (`OTHER` rows):
   - `lmacTxFrame` ORs `s5` = 0x1000;
   - `ieee80211_encap_amsdu` ORs `s8` = 0x8000;
   - `ppTxFragmentProc` ORs the original frame's word 0 (and 0x80) into each fragment, so a fragment
     inherits its frame's flags;
   - `wDev_IndicateFrame` is on the receive path (a 12-bit field);
   - `esf_buf_alloc` ORs the per-type template `g_eb_list_desc[type]+4`.

   The `BYTE` rows are ROM compression code (`tdefl_*`), not descriptors.
4. **The per-type templates set no flag.** In the 11 entries of `.data.g_eb_list_desc`, the words at
   +4 are 0x0, 0x2000 or 0x200000. The table's +4 words are never rewritten
   (`../PROOF-esf-types.md`).
5. **Static recycle clears the flags.** `esf_buf_recycle` dispatches on the pool byte `eb+26`
   through the `.rodata` table `.L70`:
   - types 5, 6, 9 and 10 go to `.L69`, `memset(desc, 0, 36)` (0x40–0x48);
   - types 2, 3, 4 and 7 go to `.L72`, which frees the buffer (adapter `_free`); the next dynamic
     allocation memsets 96 bytes, including the embedded descriptor;
   - types 1 and 8 go to `.L73`/`.L71`, which choose `.L72` or `.L69` by configuration.

   `esf_buf_free_static` also memsets the descriptor. So no flag survives reuse. Retail
   `esf_buf_recycle` is the flash copy; only `esp32c3.rom.eco7.ld` binds the ROM one.
6. **ROM `ppTxProtoProc`** (`rom.ld` binds it) stores word 0 only to set or clear 0x800, 0x8 and
   0x8000000 (rev0 0x4003e7ea/0x4003e810/0x4003e816/0x4003e826; rev3 likewise). None of the four
   flags.
7. **The `TX_DISCARD` frame is always an action frame.** `offchan_txop_start` builds it with
   `ieee80211_construct_action_vendor_spec`, which writes fc 0xd0 itself (0x16e). The public
   `esp_wifi_action_tx_req` supplies only addresses and a payload, which is copied after the header.
