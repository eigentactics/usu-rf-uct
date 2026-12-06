/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern void *r_hli_funcs_p;
extern int ets_printf(const char *, ...);

uint32_t btdm_hli_funcs_register(uint32_t address)
{
    const uint32_t magic = UINT32_C(0xFADEBEAD);
    const uint32_t version = UINT32_C(0x00010001);

    if (address == 0)
        return (uint32_t)-1;

    const volatile int32_t *log_level =
        (const volatile int32_t *)(const void *)g_bt_plf_log_level;
    const volatile uint32_t *header =
        (const volatile uint32_t *)(uintptr_t)address;

    if (*log_level > 3)
        ets_printf("MAGIC %08x VERSION %08x\n", magic, version);

    uint32_t actual_magic = header[0];
    if (actual_magic != magic) {
        if (*log_level > 0)
            ets_printf("HLI Magic mismatch: %08x, %08x\n", actual_magic, magic);
        return (uint32_t)-2;
    }

    uint32_t actual_version = header[1];
    if (actual_version != version) {
        if (*log_level > 0)
            ets_printf("HLI Version mismatch: %08x, %08x\n", actual_version, version);
        return (uint32_t)-3;
    }

    r_hli_funcs_p = (void *)(uintptr_t)address;
    return 0;
}
