<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_set_key 0xa: the key argument is never NULL

Author: a1222-scmesh (fork SC-A), 2026-12-22. **Pending independent review.** Archive: the pinned C3
`libsmartconfig.a`, member `sc_crypt.o` (`.text.sc_set_key`). Audit A-1222-full WRONG finding: the NULL arm
was witnessed only by fixture cases with a0 = 0.

## Claim

| Site | Outcome claimed unreachable |
|---|---|
| 0xa (test of a0, the key pointer) | the NULL arm (to 0x12) |

## Argument

1. **Callers.** Over the 17 pinned archives (`objdump -r`), the only relocation naming `sc_set_key` is the
   `R_RISCV_CALL` at `esp_smartconfig_start_local`+0x278 (libsmartconfig `sc_sniffer.o`). There is no
   `HI20/LO12` or data relocation against it (not address-taken), and no ESP-IDF source names it.
2. **The guard.** In `esp_smartconfig_start_local` (s2 = the `smartconfig_start_config_t *` argument):
   - +0x250 the byte load of s2+1 into a5; +0x254 a branch to .L317 when a5 is zero: continue only when cfg->esp_touch_v2_enable_crypt is set;
   - +0x256 the word load of s2+4 into a5; +0x25a a branch to .L317 when a5 is zero: continue only when cfg->esp_touch_v2_key is non-NULL;
   - +0x25c call `sc_aes_crypt_init`; +0x264 the word load of s2+4 into s2 reloads the same word; +0x268/+0x276 pass it as a0
     to `strlen` and to `sc_set_key` (+0x278). Nothing writes s2 between +0x264 and +0x276.
3. **The reload.** cfg is the app's configuration struct, owned by the app for the call (esp_smartconfig.h). A
   write to cfg->esp_touch_v2_key between +0x256 and +0x264 would be an app race on a caller-owned buffer
   during the call, out of domain (12-20 ruling). `sc_aes_crypt_init` (in-archive) writes only the AES
   context it allocates, not the caller's cfg.
4. So a0 at `sc_set_key` entry is the non-NULL pointer tested at +0x25a, and 0xa never takes its NULL arm.

## Cases

The fixture cases with a0 = 0 (generic base cases 0, 1, 3, 10, plus 4 and 7, already adapter-labelled) are
labelled by `targets._W49_ARG_RULES["sc_set_key"]`. No twin: a non-NULL key is what the other cases hold.

## Regenerating

    riscv32-esp-elf-objdump -dr --disassemble=esp_smartconfig_start_local libsmartconfig.a
    riscv32-esp-elf-objdump -r <each pinned archive> | grep -w sc_set_key
