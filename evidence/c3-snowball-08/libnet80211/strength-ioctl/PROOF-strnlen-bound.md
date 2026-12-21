<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-strnlen-bound: wifi_station_set_config_local_2.constprop.0 +0x34

Author: claude/n80-s-ioctl (libnet80211 fan-out, strength-ioctl), 2026-12-20. Reviewed: infeasible
review 51 (APPROVE-WITH-CHANGES, text only); changes applied in claude/n80-s-ioctl2.

Archive: libnet80211.a, sha256 `ce1d11b7…91290` (ieee80211_ioctl.o). The basis is a callee return
(ruling 2026-12-18: a callee-return arm is in domain only if the real callee can return that value).

## The site

```
22: li    a1,32
26: mv    a0,s2              # s2 = this body's a0 (0a: mv s2,a0)
28: call  strnlen            # R_RISCV_CALL strnlen
30: li    a5,32
34: bgeu  a5,a0,3c           # the site: 32 >= strnlen(s2, 32)
38: li    a0,32              # (the clamp the other arm would apply)
```

`reachdef.py` (this directory): the only value of a0 reaching 0x34 is strnlen's return (the call at
0x28/0x2c). a1 = 32 comes from `22: li a1,32`, and a5 = 32 from `30: li a5,32`. The fall-through arm
(0x38, return > 32) is the one never reached.

## strnlen is the mask-ROM routine, and it returns at most its bound

- The C3 app build adds the ROM libc script at `components/esp_rom/CMakeLists.txt:315-320`:
  `if(CONFIG_ESP_ROM_HAS_NEWLIB AND NOT esp32/esp32s2)` → `rom_linker_script("libc")`. The P4 eco
  branch does not apply. `ESP_ROM_HAS_NEWLIB` is a fixed C3 SoC capability (= 1), not a menu option.
  `components/esp_rom/esp32c3/ld/esp32c3.rom.libc.ld:29` binds `strnlen = 0x40000404` with a plain
  assignment, and neither eco script rebinds it.
- The retail link confirms the binding: in `local/cumulative-check/retail/c3_diagnostic.elf`,
  `strnlen` is absolute (`40000404 A strnlen`), and this body's call resolves to 0x40000404.
- 0x40000404 is a `j` into the ROM strnlen. Its body is identical in the rev0, rev3 and rev101 ROMs
  (esp-rom-elfs 20260528; rev3 sha256 `19ac22e0…`):

  ```
  add  a1,a1,a0        # end = s + n
  mv   a5,a0           # p = s
  loop: beq a5,a1,done # p == end -> stop
        lbu a4,0(a5)
        bnez a4,next   # NUL -> stop
  done: sub a0,a5,a0   # return p - s
        ret
  next: addi a5,a5,1
        j loop
  ```

  p starts at s and only increments by 1, and the loop stops when p reaches end = s + n. So the
  return value p − s is at most n, provided s + n does not wrap past 2^32.
- Regenerate: `riscv32-esp-elf-objdump -d --start-address=0x40000404 --stop-address=0x40000408 esp32c3_rev3_rom.elf`,
  then disassemble from the `strnlen` symbol (0x4005905e in rev3, 0x400586f6 in rev0, 0x40059480
  in rev101) for 0x18 bytes.

## s + 32 does not wrap

The body has two direct callers, both in wifi_set_config_process (ieee80211_ioctl.o +0x4f0 and
+0x54e, `mv a0,s6`). `reachdef.py`: s6 is `84: addi s6,s0,20`, and s0 is `20: mv s0,a0`. No call
precedes 0x20 (the instructions before it are the prologue and `1c: lbu s5,8(a0)`), so s0 is
wifi_set_config_process's own a0.

wifi_set_config_process is reached only as the `fn` of an ioctl message:
- Its address is materialised only in esp_wifi_set_config (+0x3c/+0x40), across every pinned C3
  archive; it is a local symbol, and no IDF source or ROM linker script names it.
- esp_wifi_set_config allocates a 208-byte message with osi+372, tests it non-NULL (`34: beqz a0`),
  stores `wifi_set_config_process` at +4, copies the configuration to +20, and hands the message to
  ieee80211_ioctl.
- Every call of a message's `fn` is ieee80211_ioctl_process +0xa6, with a0 = its own argument. That
  argument is always an ioctl message: see the signal-6 dispatcher census in PROOF-scan-msg-arg.md.
  ieee80211_ioctl_process's NULL arm (+0xc) never reaches the call.

So s = msg + 20, where msg is a live allocation of 208 bytes. s + 32 = msg + 52 lies inside that
object, so it cannot wrap. This object-bounds argument needs no memory-map claim. The fact that
the message is dereferenced is context only, not the basis.

The bound also holds whatever bytes the configuration contains, and whatever happens to the
message's contents. Only the pointer value matters.

## Residual

ESP32-C3 `ESP32C3_REV_MAX_FULL` is 199, so the build accepts v1.2+ silicon, and no ROM ELF exists
for those parts. The proof covers the three shipped ROMs (rev0, rev3, rev101).

## Conclusion

strnlen(s, 32) ≤ 32, so `bgeu 32, a0` at 0x34 is always taken. The fall-through arm (0x38) is
infeasible on every caller. No callback, task or configuration dependence is involved.
