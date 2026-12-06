/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llc_env_tag;
extern struct llc_env_tag *llc_env[];

extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_llc_llcp_tx_check_hack(uint32_t);

/*
 * The disassembly identifies .LC0 but does not show its contents.
 * Override LLC_ASSERT_FILE with the archive's literal if it differs.
 */
#ifndef LLC_ASSERT_FILE
#define LLC_ASSERT_FILE "llc.c"
#endif

static const char llc_assert_file[] = LLC_ASSERT_FILE;

void r_llc_llcp_state_set(uint32_t link_id, uint32_t type, uint32_t state)
{
    struct llc_env_tag *env = llc_env[link_id];
    volatile unsigned char *flags;
    uint32_t current;
    uint32_t shifted;

    if (type != 2u) {
        if (state == 3u)
            r_assert_param(type, 3u, llc_assert_file, 427u);
        else if (state == 0u)
            r_assert_param(type, 0u, llc_assert_file, 428u);
    }

    if (!env)
        return;

    flags = (volatile unsigned char *)env + 68;
    current = *flags;
    r_ble_log_internal_x1(0x404f0078u,
                          (current << 24) | (state << 16) |
                          (type << 8) | link_id);

    current = *flags;
    if ((current & 3u) == 3u || ((current >> 2) & 3u) == 3u)
        return;

    switch (type) {
    case 0u:
        if ((state & ~3u) != 0u)
            r_assert_param(3u, state, llc_assert_file, 443u);
        *flags = (unsigned char)((*flags & ~3u) | state);
        return;

    case 2u:
        if ((state & ~3u) != 0u)
            r_assert_param(3u, state, llc_assert_file, 448u);
        *flags = (unsigned char)((*flags & ~3u) | state);
        __attribute__((fallthrough));
    case 1u:
        shifted = state << 2;
        if ((shifted & ~12u) != 0u)
            r_assert_param(12u, state, llc_assert_file, 452u);
        *flags = (unsigned char)((*flags & ~12u) | shifted);
        r_llc_llcp_tx_check_hack(link_id);
        return;

    default:
        r_assert_param(link_id, type, llc_assert_file, 460u);
        return;
    }
}
