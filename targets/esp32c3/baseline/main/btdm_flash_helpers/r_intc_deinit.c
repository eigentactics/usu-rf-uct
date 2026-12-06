/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* intc.o interrupt handles (.LANCHOR0 / .LANCHOR1), exported by the archive
   rewrite so the C shares the retained storage. */
extern volatile uint32_t rwble_intr_handle;
extern volatile uint32_t bt_bb_intr_handle;

struct osi_intr_slots {
    uint32_t reserved[3];
    uint32_t (*intr_free)(uint32_t handle); /* RV32 offset 12 */
};

extern const struct osi_intr_slots *r_osi_funcs_p;

uint32_t r_intc_deinit(void)
{
    uint32_t handle = rwble_intr_handle;
    if (handle != 0u) {
        (void)r_osi_funcs_p->intr_free(handle);
        rwble_intr_handle = 0u;
    }

    handle = bt_bb_intr_handle;
    if (handle == 0u)
        return 0u;

    uint32_t result = r_osi_funcs_p->intr_free(handle);
    bt_bb_intr_handle = 0u;
    return result;
}
