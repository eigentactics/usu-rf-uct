/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * These declarations model the RV32 a0 register at each call boundary,
 * not the original source-level prototypes. An argument is harmless
 * when the callee does not use a0 on entry.
 */
extern uint32_t r_lld_con_evt_canceled_cbk_hack(void *event);
extern uint32_t r_lld_read_clock(uint32_t a0);
extern uint32_t r_lld_con_count_get(uint32_t a0);
extern uint32_t r_lld_update_con_offset(uint32_t a0);
extern uint32_t r_llc_con_conflict_check(uint32_t a0);

/*
 * When linking this as a separate object, expose the original .LANCHOR1
 * as a link-visible symbol. This must refer to the original storage.
 */
extern volatile uint32_t lld_con_anchor1[] __asm__("w59_lld_con_LANCHOR1");

uint32_t r_lld_con_evt_canceled_cbk_eco(void *event)
{
    const uint32_t hack_a0 = r_lld_con_evt_canceled_cbk_hack(event);
    const uint32_t clock = r_lld_read_clock(hack_a0);
    const uint32_t count = r_lld_con_count_get(clock);

    if (count <= 1u)
        return count;

    const uint32_t previous_clock = lld_con_anchor1[80u / sizeof(uint32_t)];
    if ((uint32_t)(clock - previous_clock) <= UINT32_C(0x1900))
        return count;

    (void)r_lld_update_con_offset(count);
    const uint32_t link_id = ((const volatile unsigned char *)event)[142];
    const uint32_t result = r_llc_con_conflict_check(link_id);
    lld_con_anchor1[80u / sizeof(uint32_t)] = clock;
    return result;
}
