/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_lld_hw_cca_end_isr(void);
extern void r_btdm_task_post_from_isr_hack(uint32_t event);
extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern int r_bt_bb_recorrect_is_dead(void);
extern void r_bt_bb_restart_hw_recorrect(void);
extern void r_lld_cca_bb_sync_found_handle(void);
extern void r_assert_param(uint32_t value, uint32_t limit,
                           const char *file, uint32_t line);
extern void r_lld_hw_cca_isr_eco(uint32_t result, uint32_t channel,
                                 uint32_t flags);

/* .LC0 of intc.o (assert file name), exported by the archive rewrite. */
extern const char r_bt_bb_isr_hack_lc0[] __asm__("w59_intc_LC0");

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

static inline void acknowledge(uint32_t mask)
{
    uint32_t value = MMIO32(0x60011090u);
    MMIO32(0x60011090u) = value | mask;
}

void r_bt_bb_isr_hack(void)
{
    const uint32_t pending = MMIO32(0x6001108cu);

    if (pending & 0x00040000u) {
        acknowledge(0x00040000u);
        r_lld_hw_cca_end_isr();
        r_btdm_task_post_from_isr_hack(5u);
    }

    if (pending & 0x00080000u) {
        acknowledge(0x00080000u);

        while ((MMIO32(0x600110d4u) & 0x20000000u) == 0u) {
            const uint32_t entry = MMIO32(0x600110d8u);
            const uint32_t result = (entry >> 15) & 0xffu;
            const uint32_t channel = (entry >> 24) & 0x3fu;
            const uint32_t flags = entry >> 30;

            if (channel > 39u)
                r_assert_param(channel, 0u, r_bt_bb_isr_hack_lc0, 173u);

            r_lld_hw_cca_isr_eco(result, channel, flags);
        }

        r_btdm_task_post_from_isr_hack(5u);
    }

    if (pending & 0x00000400u) {
        acknowledge(0x00000400u);
        if (r_sdk_config_get_opts_ext()[17] != 0 &&
            r_bt_bb_recorrect_is_dead() != 0)
            r_bt_bb_restart_hw_recorrect();
    }

    if (pending & 0x00010000u) {
        acknowledge(0x00010000u);
        if (r_sdk_config_get_opts_ext()[17] != 0)
            r_bt_bb_restart_hw_recorrect();
    }

    if (pending & 0x00008000u)
        acknowledge(0x00008000u);

    if (pending & 0x00000002u) {
        acknowledge(0x00000002u);
        if (r_sdk_config_get_opts_ext()[25] == 2u)
            r_lld_cca_bb_sync_found_handle();
    }
}
