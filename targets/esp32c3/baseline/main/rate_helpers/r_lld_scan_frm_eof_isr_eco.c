/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t scan_skip_count[];
extern uint8_t lld_scan_env[];
extern void **r_ip_funcs_p;

/* Retail calls r_lld_scan_frm_eof_isr with its own a1-a2 untouched; that naked entry forwards both to
 * code that reads them ((argfix batch, 2026-12-17)). */
extern uint32_t r_lld_scan_frm_eof_isr(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_scan_frm_eof_isr_eco(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    scan_skip_count[index] = 0;
    uint32_t result = r_lld_scan_frm_eof_isr(index, arg1, arg2);

    uint32_t env_addr;
    memcpy(&env_addr, lld_scan_env, sizeof env_addr);
    if (env_addr == 0)
        return result;

    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    uint32_t entry;
    memcpy(&entry, env + index * sizeof entry, sizeof entry);
    if (entry == 0 || env[23] == 0)
        return entry;

    typedef uint32_t (*callback_t)(uint32_t);
    callback_t callback = (callback_t)r_ip_funcs_p[588];
    return callback(entry);
}
