<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF-strnlen-bound: wifi_station_set_config_local_2.constprop.0 +0x34

Author: claude/n80-s-ioctl (libnet80211 fan-out, strength-ioctl), 2026-12-20. For independent review.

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

- In the default configuration, `components/esp_rom/CMakeLists.txt` adds `rom_linker_script("libc")`
  unconditionally for the C3 (lines 125/320 in v6.1.1). `components/esp_rom/esp32c3/ld/esp32c3.rom.libc.ld:29`
  binds `strnlen = 0x40000404`. The default libc is picolibc (`components/esp_libc/Kconfig`:
  `default LIBC_PICOLIBC`). The ROM binding applies to both libc choices.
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

wifi_set_config_process is reached only as the `fn` of an ioctl message. esp_wifi_set_config
(ieee80211_api.o) allocates the message with osi+372 and tests the result non-NULL before storing
`wifi_set_config_process` at +4 and copying the configuration to +20. ieee80211_ioctl_process calls
`fn(msg)` with the message, tested non-NULL at its +0xc. So s is a heap address plus 20: a DRAM
address far below 0xFFFFFFE0, and s + 32 cannot wrap.

The bound also holds whatever bytes the configuration contains, and whatever happens to the
message's contents. Only the pointer value matters.

## Conclusion

strnlen(s, 32) ≤ 32, so `bgeu 32, a0` at 0x34 is always taken. The fall-through arm (0x38) is
infeasible on every caller. No callback, task or configuration dependence is involved.
