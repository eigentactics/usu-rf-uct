<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Addendum to reviews 43 and 46: the g_pm escape rows (gpm-close, 2026-12-22)

**Approved.** An independent Claude reviewer (coordinator-run) approved the re-approval of
`pm_handle_tbtt_interval` 0x24 (review 43, `g_pm`+11) and `pm_coex_tbtt_process` 0x11e (review 46,
`g_pm`+15) in the review 81 re-check, 2026-12-22 ([REVIEW-81.md](REVIEW-81.md)). Their strength_hold
"re-review pending: g_pm escape rows (2026-12-22)" is lifted.

Both approvals rest on a complete writer set for one byte of `g_pm` (a 584-byte `.bss` object in
libpp `pm.o`). The order-independent census ([README](README.md), "g_pm escape census") found the
writer rows reviews 43 and 46 list, and 155 escape sites. Of those, 48 were open (1 timer argument,
5 mesh-quick, 42 ROM) and 7 were candidates (4 empty-stub, 3 gpio-debug). That count missed one more
open row, a second timer argument (review 81: the classifier misread flash `jr` rows; see "Revision
after review 81" below). This addendum closes all of them. It also covers 15 ROM tail-call sites that the census tool did not report before its romjr fix (item 4b). Each item below
says what it rests on.

**Result.** Over the census with the three mesh-quick sites resolved and both timer arguments seeded
([census-gpm-close.txt](census-gpm-close.txt), 12 worklist orders, union), the writers of +11 and +15
are unchanged: the six flash writers of +11 that review 43 lists, the seven +15 stores of
[gpm-stores.txt](gpm-stores.txt), the ROM `pm_parse_beacon` copies (dead, item 4) and the
`pm_attach` memset. Every escape row is settled ([escapes-gpm-close.tsv](escapes-gpm-close.tsv)):

| Class | Rows | Basis |
|---|---:|---|
| not-passed | 37 (36 before the romjr fix; +1 `pm_check_state` 0x50, item 4b) | declared OS-adapter prototypes (A-PROTO): the row's **argument register** is at or above the slot's arity. Both were checked: the register is parsed from the row text (`argreg()`; a flash tail call's text is `jr rX (tail or switch) aN`, and aN is the argument; controls in `controls-gpm-close/run-classify-control.sh`), and the slots are 176, 228, 236, 240, 252, 264, 400, 424 and 444. None is 456/460 or another prototype with a function-pointer parameter (the osi_arity.py parsing bug, coordinator 2026-12-22); checked by hand against `esp_private/wifi_os_adapter.h` |
| settled:timer-extent | 62 | item 1 (10 of these were labelled not-passed before review 81) |
| settled:console | 1 | unchanged (wifi_log, ruling 2026-12-21) |
| settled:timer-arg-chain | 2 | item 2 (two sites) |
| settled:resolved | 3 sites (were 5 rows) | item 3 |
| settled:rom-dead / rom-nondefault / rom-timer-extent | 38 / 7 / 12 | item 4 |
| settled:empty-stub | 5 (4 + 1 new, item 2) | item 5a |
| settled:gpio-debug-excluded | 2 (was 3, item 3) | item 5b |

## 1. Timer objects (62 rows): the source summary

This is now in the classifier as `ETS_TIMER` / `TIMER_EXTENT`, with file and line citations. The C3
OS adapter fills slots 228/232/236/240 with `esp_coex_common_timer_{disarm,done,setfn,arm_us}_wrapper`
(`esp_wifi/esp32c3/esp_adapter.c` 639-642; `esp_coex/esp32c3/esp_coex_adapter.c` 102-120). Each
wrapper is one direct call of `ets_timer_*` (`esp_timer/src/ets_timer_legacy.c` 43-99, bound by no C3
ROM ld script). Through the pointer:

- `setfn` may memset the 20-byte `ETSTimer` and write +4 and +16 (+16 through `esp_timer_create`'s
  out-parameter).
- `done` writes +16 and +4.
- `arm_us` and `disarm` only read.

None of them keeps the pointer (the esp_timer keeps only the callback and `parg`). Every timer object
in these rows is at `g_pm`+180 or higher, so the writes stay in [+180, +200) or higher.

## 2. The timer arguments (pm_attach 0x178; pm_beacon_monitor_init 0x66)

`pm_attach` passes `&g_pm` as `parg` to `_timer_setfn`, with the callback `pm_beacon_monitor_timeout`.
The pointer reaches code in this order:

1. **esp_timer task.** `pm_beacon_monitor_timeout(arg)` is `mv a1,a0; li a0,9; tail
   pp_timer_process`.
2. **`pp_timer_process(9, arg)`** loads the word at pp_timer.o's `.LANCHOR3`. That is
   `.bss.s_timer_post` (4 bytes, local; the README's "pp.o" was wrong). It returns -1 if the word is
   NULL, and otherwise tail-calls it with (8, 9, arg).
   - **Writer census of `s_timer_post`:** the only relocations against pp_timer.o `.LANCHOR3` are
     the store in `pp_timer_register_post_cb` and the load in `pp_timer_process`.
     `pp_timer_register_post_cb`'s only caller is `ic_register_timer_post_cb` (libpp), whose only
     caller is `ieee80211_ioctl_init` (libnet80211), with the constant `ieee80211_timer_process`.
   - Across the 17 archives, the C3 ROM ld scripts and ESP-IDF sources, nothing else names either
     register function, and the three ROM listings contain neither name.
3. **`ieee80211_timer_process(8, 9, arg)`** allocates 8 bytes (slot 360, `_malloc`) and stores
   `msg[0]` = 9 (sb) and `msg+4` = arg (sw), then calls `pp_post(8, msg)`. If `pp_post` fails, it frees
   `msg` (slot 176). Its `wifi_log` calls pass the scalar 9 only.
   - `pp_post` does not dereference `msg`: it copies {8, msg} into `xphyQueue`.
   - For signal 8 the pending-count path always posts (`sig-6 <= 2`).
4. **ppTask** (bound to ROM by esp32c3.rom.ld). Signal 8 calls `pp_wdev_funcs`+356 with a0 = the
   queued pointer:
   - jump-table entry 8 at 0x3ff1b5b4 / 0x3ff1b5c8 / 0x3ff1b86c in rev0/rev3/rev101 goes to `lw
     a0,12(sp); lw a5,356(table); jalr a5`;
   - `wdev_funcs_init` stores `pp_timer_do_process` at table+256+100;
   - `slots.py rom ... 356` finds ROM ppTask as the only reader in all three revisions.

   The flash ppTask (unused while ROM-bound) calls `pp_timer_do_process` directly.
5. **`pp_timer_do_process(msg)`** looks `msg[0]` = 9 up in `g_pp_timer_info`, which holds 15 {id, fn}
   pairs:
   - entry 9 has id 9 and fn = `pp_timer_beacon_monitor` (from the section's relocations);
   - `g_pp_timer_info` is read only through pp_timer.o `.LANCHOR1`, in `pp_timer_do_process`;
   - no relocation in the 17 archives names it, and no C3 ROM ld script or ESP-IDF source does.

   It calls `fn(msg)`, then frees `msg` (slot 176).
6. **`pp_timer_beacon_monitor(msg)`** calls `pm_beacon_monitor_timeout_process(*(msg+4))`, that is,
   with a0 = `&g_pm`.

So `&g_pm` reaches code only as a0 of `pm_beacon_monitor_timeout_process`, on ppTask. The value is
otherwise held only in the heap message, which no other code reads: it is freed on both paths. That
entry was given to the census as a seed (`gpm_close_flow.py --seed
libpp.a:pm_beacon_monitor_timeout_process:a0=g_pm+0`), so everything reached from it is analysed with
the address:

- stores at +19, +385 and +388 (not the targets);
- a0 = `&g_pm` into `pm_beacon_add_loss_counter`, which tail-calls `ptr_beacon_offset_funcs`+40 with
  it: one new escape row, settled in 5a;
- no other row.

The classifier marks the setfn row settled only when the census JSON carries this seed.

**The second site (review 81).** `pm_beacon_monitor_init` 0x66 tail-calls slot 236 `_timer_setfn` with
a0 = `beacon_monitor_data` (pm.o `.bss.beacon_monitor_data.0`), a1 = `pm_beacon_monitor_tbtt_timeout`
and a2 = `&g_pm` (`.LANCHOR0`). The path is the same as above with id 10:

1. `pm_beacon_monitor_tbtt_timeout(arg)` is `mv a1,a0; li a0,10; tail pp_timer_process`.
2. The message goes `s_timer_post` → `ieee80211_timer_process(8, 10, arg)` → ppTask signal 8 →
   `pp_timer_do_process`.
3. `g_pp_timer_info` entry 10 is {10, `pp_timer_beacon_monitor_tbtt`}: the data word at +0x50 and the
   relocation at +0x54.
4. `pp_timer_beacon_monitor_tbtt(msg)` calls `pm_beacon_monitor_tbtt_timeout_process(*(msg+4))`.

That function reads +392 (`lw a0,392(a0)`), passes the loaded `beacon_monitor_data` pointer to slot
228 `_timer_disarm`, and tail-calls `pm_tbtt_process` with a0 = 0. It stores nothing through the
argument and passes nothing derived from it. The census carries the second seed
(`--seed libpp.a:pm_beacon_monitor_tbtt_timeout_process:a0=g_pm+0`, in `TIMER_ARG_CHAINS`), and no row
for +11 or +15 comes from it. Review 81 confirmed this with its own full-scope run.

## 3. esp_mesh_quick_funcs slots +120, +136, +140

[`../../libnet80211/proofs2/mq-slots.txt`](../../libnet80211/proofs2/mq-slots.txt) (on main) gives the
slots' contents: +120 `esp_mesh_pm_tbtt_timeout_process`, +136 `esp_mesh_pm_go_to_sleep`, +140
`esp_mesh_pm_go_to_wake`, written only by `esp_mesh_quick_funcs_init`. The only other writer is the
`esp_mesh_quick_funcs_deinit` memset to 0, and a call through 0 writes nothing.

`gpm_close_flow.py --resolve` turns the three calls into direct calls of those functions:

- `pm_mesh_set_next_tbtt` 0x40 (jalr a4, a5 = `&g_pm`);
- `pm_go_to_sleep` 0x6a (tail `jr a5`, a1/a2 = `g_pm`+22/+21);
- `pm_go_to_wake` 0x9c (jalr a5, a1/a2 = +22/+21).

globflow then analyses the callees, and everything they call, with the caller's a0-a7. The result
has no row for +11 or +15 from them: no store and no escape. The positive control (target `g_pm:21-22`)
shows their byte stores through a1 and a2, which are absent without the resolution
([controls-gpm-close.txt](controls-gpm-close.txt)).

Resolving `pm_go_to_sleep`'s `jr a5` as a tail call also removes a spurious path. Unresolved, globflow
follows a flash `jr` to every label of the function, so a2 = +21 reached `pm_send_nullfunc` and then
`wifi_gpio_debug`. That is why the gpio-debug a2 row is gone.

## 4. ROM rows

### 4a. The 42 census rows

[romlive.py](romlive.py) lists every way into a ROM body, for each revision:

- an ld binding of the name or its `__call_` stub, in a default or non-default script (eco7*.ld only
  when CONFIG_ESP32C3_REV_MIN >= 101; the default is 3);
- direct jal/j calls (transitively);
- lui/addi address forms in ROM code;
- aligned data words, in every PROGBITS section.

Controls: a call-only body, two code-address bodies, a data-word body, the default and non-default ld
cases, and an ld-line mutation that turns DEAD into ENTERABLE ([romlive-controls.txt](romlive-controls.txt)).

Results (identical in rev0, rev3 and rev101; [romlive.txt](romlive.txt)):

- **DEAD:** `pm_enable_active_timer`, `pm_on_beacon_rx`, `pm_parse_beacon`, `pm_sleep`,
  `pm_tbtt_process`, `pm_tx_data_done_process`, `pm_process_tim`. Their names are commented out in
  every C3 ROM script, and no ROM code calls them or holds their or their stub's address. 38 rows,
  plus the ROM `pm_parse_beacon` STORE rows, which review 43 already called unbound.
- **NON-DEFAULT:** `pm_rx_data_process`, bound only by esp32c3.rom.eco7.ld. 4 rows.
- **ENTERABLE:** `pm_enable_sleep_delay_timer` (esp32c3.rom.ld). Its rows are a0 = `*g_pm_ptr`+260 to
  slot 228 `_timer_disarm` (all three revisions): timer extent (item 1). 3 rows.

rev0 is also outside the default image (REV_MIN 3 refuses to boot on it). It is classified anyway.

### 4b. ROM tail calls that globflow does not report (new; a tool gap)

globflow follows a ROM `jr rX` that is not a return as a jump to every instruction of the function,
and records no escape. A tail call through a slot with a target address in a0-a7 was therefore
invisible. The first version of `gpm_close_flow.py` reported these as ESC_ROMJR rows. There are 15 sites (5 functions × 3
revisions):

- **DEAD:** `pm_enable_active_timer` `jr t1` a0.
- **NON-DEFAULT:** `pm_rx_data_process` `jr t1` a5.
- **ENTERABLE, tail to a timer slot with a0 = `*g_pm_ptr`+180 or +260** (rom-timer-extent):
  - `pm_enable_sleep_delay_timer`: slot 240 `_timer_arm_us`;
  - `pm_disable_sleep_delay_timer`: slot 228;
  - `pm_disable_dream_timer`: slot 228.

  Read from all three listings; the classifier's `ROM_SLOTS` table.

**Fixed since (romjr, 2026-12-22).** globflow.py and romflow.py now classify every non-return ROM
`jr`. One that is not a proven local jump table is an indirect tail call: in globflow these 15 sites are
ESC_IND rows `jr t1 (rom tail) aN`, and the classifier reads them as above. The census files here are
from the fixed tool and `gpm_close_flow.py` no longer adds rows of its own. Re-running every other
tracked census over ROM bodies found no new row and no changed conclusion; see
[`../../libnet80211/globals/ROMJR.md`](../../libnet80211/globals/ROMJR.md).

The fixed tool also reports one more flash site, `pm_check_state` 0x50. There, a ROM tail call's a0
(`g_pm`+260) comes back as a return value and reaches slot 400 `_coex_status_get(void)`, so it is
not-passed.

## 5. Candidates

### 5a. ptr_beacon_offset_funcs slots (5 rows)

The pointer is `pm_beacon_offset.o` `.LANCHOR13` (4 bytes):

- **The pointer's only store:** `pm_funcs_init`, the result of slot 352 `_calloc(1, 68)`.
  `pm_funcs_deinit` frees it and stores 0.
- **The table's contents:** filled by `pm_beacon_offset_funcs_init`. In the default image that is
  wifi_init.c's strong definition (`#ifndef CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`, default n;
  the libpp one is weak). It calls `pm_beacon_offset_funcs_empty_init`, whose 17 stores give the
  classifier's `EMPTY_STUB_SLOTS`. The stubs it installs are `ret`, `li a0,0; ret` or another
  constant return, and access no memory.
- **Census of the table pointer's uses:** [table_uses.py](table_uses.py), a CFG may-analysis with
  controls in [controls-gpm-close/](controls-gpm-close/) (store-through, join across a branch, killed
  register).
  - Over the 14 libpp functions that load `ptr_beacon_offset_funcs` by name, it finds no store
    through the loaded pointer, no store of it, and no call or return carrying it. Each load only
    feeds a slot load ([table-uses-pbo.txt](table-uses-pbo.txt)).
  - The `.LANCHOR13` references in `pm_beacon_offset.o` are the four functions above, read by hand.
  - No other archive and no C3 ROM listing names the symbol.

The rows are slot +0, +12 (`pm_on_sample_beacon`), +16 (two branch-target rows) and +40 (item 2),
each called with `g_pm`-derived arguments. The callees are `empty_func_p_void_r_void`/`_r_bool`: no
writes.

### 5b. wifi_gpio_debug's callback (2 rows)

`wifi_gpio_debug` tail-calls the word at pp_debug.o `.LANCHOR0` if it is non-NULL. That `.bss`
word's only store is `wifi_set_gpio_debug_cb` (relocations of pp_debug.o). Nothing in the 17 archives
or the three ROM listings calls that function or takes its address. ESP-IDF calls it only in
`esp_coex/src/coexist_debug.c` under `#if CONFIG_ESP_COEX_GPIO_DEBUG` (default n). Per the contexts-2
ruling (b), that is excluded, and its declaration is in a `private/` header, so it is not public API.
In the default image the word stays NULL and the call never happens.

## Revision after review 81 (2026-12-22)

Review 81 (CHANGES) found that the classifier took the call register as the argument register on
flash tail-call rows (`jr a5 (tail or switch) aN` gave a5). Every such row then looked not-passed:
- 10 timer-object rows were mislabelled (they are timer-extent);
- one open row was hidden, the second timer argument (item 2).

The census rows themselves were right. This revision:
- parses aN (`argreg()`);
- adds classifier controls (a `jr` row with a0 to `_timer_disarm`; a `jr` row with a2 to `_timer_setfn`
  outside the known sites, which must stay open; the first version labels both not-passed);
- adds the second chain and its seed;
- re-runs the union census.

Counts: not-passed 36 (was 47), timer-extent 62 (was 52), timer-arg-chain 2 (was 1); the rest as
before.

## What a reviewer should check

- **The two tools:**
  - `gpm_close_flow.py`: does `--resolve` model a jalr/jr as globflow models a direct call or tail
    call, and does `--seed` only add to the entry state?
  - `romlive.py`: are the entry forms complete for ROM? There are no auipc code-address pairs in the
    C3 ROM, and the count is printed.
- **The two hand chains:** item 2 (timer argument through the heap message) and item 5a (table
  writers).
- **Item 4b:** a gap in globflow and romflow, now fixed in both tools (ROMJR.md has its own controls).

## Reproduce

    # on a heavy host, nice'd (see README "Commands" for LST and the archive list)
    G=evidence/c3-snowball-08/libnet80211/globals; P=evidence/c3-snowball-08/libpp/refresh
    R="--resolve libpp.a:pm_mesh_set_next_tbtt@0x40=esp_mesh_pm_tbtt_timeout_process \
       --resolve libpp.a:pm_go_to_sleep@0x6a=esp_mesh_pm_go_to_sleep \
       --resolve libpp.a:pm_go_to_wake@0x9c=esp_mesh_pm_go_to_wake \
       --seed libpp.a:pm_beacon_monitor_timeout_process:a0=g_pm+0 \
       --seed libpp.a:pm_beacon_monitor_tbtt_timeout_process:a0=g_pm+0"
    python3 -B $G/order_sweep.py $P/gpm_close_flow.py out/gpm-close $R --lst LST --idf $IDF_PATH \
      --archives <17 archives> --rom-elf esp32c3_rev{0,3,101}_rom.elf --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/*.ld \
      --target g_pm:11-11 --target g_pm:15-15
    python3 -B $G/report.py out/gpm-close-h0.json > census-gpm-close.txt
    for r in 0 3 101; do echo "#### rev$r"; python3 -I $P/romlive.py esp32c3_rev${r}_rom.elf rom$r.dis \
      $IDF_PATH/components/esp_rom/esp32c3/ld <the 11 pm_* names in romlive.txt>; done > romlive.txt
    python3 -I $P/classify_gpm_escapes.py out/gpm-close-union.json libpp.dis osi.json romlive.txt > escapes-gpm-close.tsv
    python3 -I $P/table_uses.py libpp.dis ptr_beacon_offset_funcs > table-uses-pbo.txt
    python3 -I $P/table_uses.py $P/controls-gpm-close/table-uses-control.s ctl_tbl
    $P/controls-gpm-close/run-classify-control.sh osi.json
