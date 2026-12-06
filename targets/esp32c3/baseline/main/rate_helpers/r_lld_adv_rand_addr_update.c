/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t adv_env_word_t __attribute__((__may_alias__));

/* Register-level call signatures for the pinned RV32 ABI. */
typedef uint32_t (*osi_enter_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*osi_exit_fn)(uint32_t);
typedef uint32_t (*plf_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*plf_base_fn)(uint32_t);

uint32_t r_lld_adv_rand_addr_update(uint32_t index,
                                   uint32_t addr_lo,
                                   uint32_t addr_hi)
{
    uint32_t a0 = ((osi_enter_fn)r_osi_funcs_p[5])(index, addr_lo, addr_hi);
    uintptr_t slot = (uintptr_t)lld_adv_env + index * 4u;
    uintptr_t env = *(const adv_env_word_t *)slot;

    if (env == 0) {
        a0 = ((plf_assert_fn)r_plf_funcs_p[2])(0u, "lld_adv.c", 0xe9fu);
    } else if ((*(const uint8_t *)(env + 139u) & 1u) != 0) {
        uint32_t offset = index * 90u;

        a0 = ((plf_base_fn)r_plf_funcs_p[47])(1024u);
        *(volatile uint16_t *)(uintptr_t)(a0 + offset + 6u) =
            (uint16_t)addr_lo;

        a0 = ((plf_base_fn)r_plf_funcs_p[47])(1024u);
        *(volatile uint16_t *)(uintptr_t)(a0 + offset + 8u) =
            (uint16_t)(addr_lo >> 16);

        a0 = ((plf_base_fn)r_plf_funcs_p[47])(1024u);
        *(volatile uint16_t *)(uintptr_t)(a0 + offset + 10u) =
            (uint16_t)addr_hi;
    }

    /* The original tail jump leaves a0 unchanged on entry to this slot. */
    return ((osi_exit_fn)r_osi_funcs_p[6])(a0);
}
