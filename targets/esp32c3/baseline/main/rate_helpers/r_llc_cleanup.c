/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint32_t (*release_fn)(uint32_t);
typedef void (*set_state_fn)(uint32_t, uint32_t);
typedef void (*set_timer_fn)(uint32_t, uint32_t, uint32_t);

static uint32_t load_word(const void *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

uint32_t r_llc_cleanup(uint32_t link_id)
{
    uint8_t *slot = llc_env + (link_id << 2);
    uint32_t env_addr = load_word(slot);
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    uint32_t node = load_word(env + 40);

    while (node != 0) {
        uint32_t next = load_word((const void *)(uintptr_t)node);
        ((release_fn)r_modules_funcs_p[272 / 4])(node);
        node = next;
    }

    uint32_t buffer = load_word(env + 4);
    if (buffer != 0)
        ((release_fn)r_modules_funcs_p[272 / 4])(buffer - 12u);

    buffer = load_word(env);
    if (buffer != 0)
        ((release_fn)r_modules_funcs_p[272 / 4])(buffer - 12u);

    ((set_timer_fn)r_ip_funcs_p[1640 / 4])(link_id, 0, 0);
    ((set_timer_fn)r_ip_funcs_p[1640 / 4])(link_id, 1, 0);
    ((set_state_fn)r_modules_funcs_p[340 / 4])((link_id << 8) | 1u, 255u);

    uint32_t result = ((release_fn)r_modules_funcs_p[272 / 4])(env_addr);
    const uint32_t zero = 0;
    memcpy(slot, &zero, sizeof zero);
    return result;
}
