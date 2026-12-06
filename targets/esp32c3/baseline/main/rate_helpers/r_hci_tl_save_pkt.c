/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t hci_tl_env[];
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) hci_tl_word;
typedef void (*hci_tl_assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_hci_tl_save_pkt(uint32_t src, uint32_t len)
{
    volatile hci_tl_word *const dst_slot =
        (volatile hci_tl_word *)(void *)(hci_tl_env + 40);

    if (*dst_slot == 0) {
        hci_tl_assert_fn assert_fn = (hci_tl_assert_fn)r_plf_funcs_p[2];
        assert_fn(0, "hci_tl.c", 1432);
    }

    /* Reload the destination after the platform callback. */
    return (uint32_t)(uintptr_t)memcpy((void *)(uintptr_t)*dst_slot,
                                       (const void *)(uintptr_t)src,
                                       (size_t)len);
}
