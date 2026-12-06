/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) llc_slot_word_t;
typedef const uint8_t *(*plf_slot14_fn_t)(void *);

uint32_t hci_le_set_data_len_cmd_pre_handler(void *arg)
{
    const uint32_t index = (uint32_t)(uintptr_t)arg;
    const volatile llc_slot_word_t *const slot =
        (const volatile llc_slot_word_t *)
        ((uintptr_t)llc_env + (index << 2));

    const plf_slot14_fn_t get_config =
        (plf_slot14_fn_t)((void *volatile *)r_plf_funcs_p)[14];
    const uint32_t saved_env = *slot;
    const volatile uint8_t *const config = get_config(arg);

    if (index >= config[13])
        return 0;

    const uint32_t current_env = *slot;
    if (current_env == 0)
        return 0;

    const volatile uint8_t *const current =
        (const volatile uint8_t *)(uintptr_t)current_env;
    if ((current[68] & 3u) == 3u)
        return 0;

    const volatile uint8_t *const saved =
        (const volatile uint8_t *)(uintptr_t)saved_env;
    return (saved[69] >> 4) & 2u;
}
