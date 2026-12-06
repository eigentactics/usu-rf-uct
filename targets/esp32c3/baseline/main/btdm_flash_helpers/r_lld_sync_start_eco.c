/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));

extern uint32_t r_lld_sync_start(uint32_t index, const void *params);
extern const void *r_sdk_config_get_opts(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x2(uint32_t event, uint32_t arg1, uint32_t arg2);
extern void *volatile lld_sync_env[];

uint32_t r_lld_sync_start_eco(uint32_t index, const void *params)
{
    uint32_t result = r_lld_sync_start(index, params);
    const volatile unsigned char *opts = r_sdk_config_get_opts();

    if (index < opts[13] && lld_sync_env[index] != 0) {
        uintptr_t offset = 90u * index;
        uintptr_t read_base = r_emi_get_mem_addr_by_offset(1024u);
        uint16_t value = *(const volatile alias_u16 *)(read_base + offset);
        uintptr_t write_base = r_emi_get_mem_addr_by_offset(1024u);

        *(volatile alias_u16 *)(write_base + offset) =
            (uint16_t)(value & 0xffdfu);
    }

    const volatile unsigned char *bytes = params;
    uint32_t field14 = *(const volatile alias_u16 *)(bytes + 14);
    uint32_t field11 = bytes[11];

    r_ble_log_internal_x2(0x40050153u,
                         (result << 24) | (index << 16) | field14,
                         field11);
    return result;
}
