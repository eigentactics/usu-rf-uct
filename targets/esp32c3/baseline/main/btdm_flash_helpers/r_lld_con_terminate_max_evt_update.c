/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *volatile lld_con_env[];

/*
 * .LANCHOR1 is local to lld_con.o. When linking this replacement as
 * a separate object, expose that same address as a global symbol
 * and set LLD_CON_ANCHOR_SYM to its assembler name.
 */
#ifndef LLD_CON_ANCHOR_SYM
#define LLD_CON_ANCHOR_SYM "w59_lld_con_LANCHOR1"
#endif
extern volatile unsigned char lld_con_anchor[] __asm__(LLD_CON_ANCHOR_SYM);

extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_sch_arb_remove(void *, uint32_t);
extern void r_lld_con_cleanup(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_terminate_max_evt_update(uint32_t link_id, uint32_t reset)
{
    unsigned char *env = lld_con_env[link_id];
    if (env == 0)
        return 0;

    volatile unsigned char *entry = lld_con_anchor + (link_id << 2);
    if (entry[2] == 0)
        return 0;

    if (reset != 0) {
        entry[3] = 0;
        return 0;
    }

    uint8_t count = (uint8_t)(entry[3] + 1u);
    entry[3] = count;
    if (count <= 5u)
        return 0;

    if (((volatile unsigned char *)env)[143] == 2u)
        return 0;

    r_ble_log_internal_x1(UINT32_C(0x400300f9),
                          ((uint32_t)count << 8) | link_id);
    r_sch_arb_remove(env, 1u);
    r_lld_con_cleanup(link_id, 1u, 22u);
    return 1;
}
