/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) llc_env_word_t;
typedef uint32_t (*llc_report_fn)(uint32_t, uint32_t, const char *,
                                 uint32_t);
typedef uint32_t (*llc_update_fn)(uint32_t);

static uint32_t llc_report(uint32_t first, uint32_t second, uint32_t line)
{
    return ((llc_report_fn)r_plf_funcs_p[3])(first, second, "llc.c", line);
}

uint32_t r_llc_llcp_state_set(uint32_t link_id, uint32_t selector,
                             uint32_t state)
{
    uint32_t result = link_id;
    uint32_t slot = link_id << 2;
    uintptr_t env_addr =
        *(const llc_env_word_t *)(const void *)(llc_env + slot);

    if (selector != 2) {
        if (state == 3)
            result = llc_report(selector, 3, 427);
        else if (state == 0)
            result = llc_report(selector, 0, 428);
    }

    if (env_addr == 0)
        return result;

    uint8_t *flags = (uint8_t *)(env_addr + 68u);
    uint32_t initial = *flags;

    if ((initial & 3u) == 3u || (initial & 12u) == 12u)
        return result;

    switch (selector) {
    case 0:
        if ((state & ~3u) != 0)
            result = llc_report(3, state, 443);
        *flags = (uint8_t)((*flags & ~3u) | state);
        return result;

    case 2:
        if ((state & ~3u) != 0)
            llc_report(3, state, 448);
        *flags = (uint8_t)((*flags & ~3u) | state);
        /* fall through */
    case 1: {
        uint32_t shifted = state << 2;

        if ((shifted & ~12u) != 0)
            llc_report(12, state, 452);
        *flags = (uint8_t)((*flags & ~12u) | shifted);
        return ((llc_update_fn)r_ip_funcs_p[366])(link_id);
    }

    default:
        return llc_report(link_id, selector, 460);
    }
}
