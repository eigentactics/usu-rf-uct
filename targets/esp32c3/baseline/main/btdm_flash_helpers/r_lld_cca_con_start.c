/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* libbtdm_app_flash.a(lld_cca.o) r_lld_cca_con_start: Bug C5-1 (ledger-truth item 3), a return-register
 * mismatch.
 *
 * The flash-only controller's copy calls its own CCA helpers directly. The ledger graded this body
 * against rate_helpers/r_lld_cca_con_start.c, the IRAM controller's C, which calls them through
 * r_ip_funcs_p; in our flash-only images btdm_flash_rom_tables.c points that table at the same flash
 * functions, so the calls match. What differs is a0 on the chan_handle(0) path: flash retail returns
 * the anchor it just stored (timestamp + rwip_prog_delay - 1), the IRAM C chan_handle's result. Its
 * caller, r_lld_cca_evt_cbk, tail-calls it, so the value reaches that callback's caller. This copy
 * follows the flash retail exactly, a0 included: a tail-call's result, chan_handle(1)'s result, or
 * the stored anchor.
 */
#include <stdint.h>

extern uint8_t *volatile p_lld_cca;
extern volatile uint8_t rwip_prog_delay[];

extern uint32_t r_lld_cca_lbt_handle(uint32_t timestamp);
extern void r_lld_cca_chm_update_check(void);
extern uint32_t r_lld_cca_chan_handle(uint32_t mode);
extern uint32_t r_lld_cca_sw_chan_check(uint32_t index);

uint32_t r_lld_cca_con_start(uint32_t timestamp)
{
    uint8_t *env = p_lld_cca;
    uint16_t config = *(volatile uint16_t *)(env + 4);
    volatile uint8_t *record = *(uint8_t *volatile *)(env + 40) + 12u * env[8];

    if (config & 0x10u)
        return r_lld_cca_lbt_handle(timestamp);

    if (config & 0x04u)
        r_lld_cca_chm_update_check();

    uint8_t state = record[0];
    if (state & 0x04u)
        return r_lld_cca_chan_handle(1);

    if (state & 0x02u) {
        uint8_t *now_env = p_lld_cca;
        uint32_t elapsed = ((timestamp - *(volatile uint32_t *)(record + 4)) << 4) >> 4;
        uint32_t threshold = 2u * *(volatile uint16_t *)(now_env + 18);
        uint32_t cap = 640u * now_env[37];
        if (threshold < cap)
            threshold = cap;
        if (elapsed >= threshold)
            record[0] = (uint8_t)((state & ~0x02u) | 0x01u);
    }

    uint32_t result;
    if (record[0] & 0x01u) {
        r_lld_cca_chan_handle(0);
        result = timestamp + rwip_prog_delay[0] - 1u;
        *(volatile uint32_t *)(record + 4) = result;
        record[0] = (uint8_t)(record[0] & ~0x08u);
    } else {
        result = r_lld_cca_chan_handle(1);
    }

    env = p_lld_cca;
    if (*(volatile uint16_t *)(env + 4) & 0x02u)
        return r_lld_cca_sw_chan_check(env[8]);
    return result;
}
