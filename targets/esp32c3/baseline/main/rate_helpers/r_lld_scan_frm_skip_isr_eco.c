/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_scan_env[];
extern uint8_t scan_skip_count[];
extern void **r_ip_funcs_p;
extern uint32_t r_lld_scan_frm_skip_isr(uint32_t);

typedef uint32_t scan_word_t __attribute__((__may_alias__));
typedef uint32_t (*scan_ip_fn_t)(uint32_t);

static inline uint32_t scan_load_word(uint32_t address)
{
    return *(const volatile scan_word_t *)(uintptr_t)address;
}

uint32_t r_lld_scan_frm_skip_isr_eco(uint32_t index)
{
    const uint32_t env_slot = (uint32_t)(uintptr_t)lld_scan_env;
    const uint32_t entry_offset = index << 2;
    uint32_t env = scan_load_word(env_slot);
    uint32_t check_after = 0;

    if (env != 0) {
        const uint32_t entry = scan_load_word(env + entry_offset);

        if (entry != 0) {
            volatile uint8_t *const counter = scan_skip_count + index;
            const uint8_t count = (uint8_t)(*counter + 1u);
            check_after =
                *(const volatile uint8_t *)(uintptr_t)(entry + 61u) == 1u;

            void **const table = *(void **volatile *)&r_ip_funcs_p;
            *counter = count;
            const scan_ip_fn_t get_clock =
                (scan_ip_fn_t)((void *volatile *)table)[153];
            const uint32_t clock = get_clock(index);
            uint32_t delay = (uint32_t)count << 2;
            if (delay > 32u)
                delay = 32u;

            *(volatile scan_word_t *)(uintptr_t)(entry + 4u) =
                (clock + delay) & UINT32_C(0x0ffffffe);
        }
    }

    const uint32_t result = r_lld_scan_frm_skip_isr(index);
    if (!check_after)
        return result;

    env = scan_load_word(env_slot);
    if (env == 0)
        return result;

    const uint32_t entry = scan_load_word(env + entry_offset);
    if (entry == 0 ||
        *(const volatile uint8_t *)(uintptr_t)(env + 23u) == 0)
        return entry;

    void **const table = *(void **volatile *)&r_ip_funcs_p;
    const scan_ip_fn_t finish =
        (scan_ip_fn_t)((void *volatile *)table)[588];
    return finish(entry);
}
