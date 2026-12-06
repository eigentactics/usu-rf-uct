/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern int phy_printf(const char *, ...);

extern void rom2_wait_hw_freq_busy_new(uint32_t);
extern uint32_t ram2_rfpll_cap_correct(uint32_t, uint32_t);
extern uint32_t rom2_ulp_code_track(uint32_t);

#define OFF(field) offsetof(struct phy_param, field)

typedef uint16_t phy_u16 __attribute__((__may_alias__));
typedef int16_t phy_s16 __attribute__((__may_alias__));
typedef uint32_t (*phy_word_call)(uint32_t);

static inline int32_t phy_read_s16(unsigned offset)
{
    return *(const volatile phy_s16 *)(PHY_PARAM_BYTES + offset);
}

uint32_t ram2_rfpll_cap_track(uint32_t report)
{
    volatile uint8_t *const p = PHY_PARAM_BYTES;
    int32_t threshold = 10;
    int32_t current, previous;
    uint32_t a0;

    if (p[OFF(track_temp_debug_flag)] & 1u)
        threshold = p[OFF(track_temp_delta)];

    current = phy_read_s16(OFF(temp_code));
    previous = phy_read_s16(OFF(pll_track_temp_code));
    a0 = ((phy_word_call)g_phyFuns->abs_temp)(
        (uint32_t)(current - previous));

    if ((int32_t)a0 < threshold || p[797] != 0)
        return a0;

    p[797] = 1;
    p[801] = 0;

    /* Forward the RV32 a0 value at calls with no intervening a0 setup. */
    a0 = ((phy_word_call)g_phyFuns->phy_dis_hw_set_freq)(a0);
    rom2_wait_hw_freq_busy_new(a0);

    a0 = ram2_rfpll_cap_correct(p[155], 1);
    if (report != 0) {
        previous = phy_read_s16(OFF(pll_track_temp_code));
        current = phy_read_s16(OFF(temp_code));
        a0 = (uint32_t)phy_printf("temp=%d,%d,delta=%d\n",
                                  (int)current, (int)previous, (int32_t)a0);
    }

    *(volatile phy_u16 *)&phy_param.pll_track_temp_code =
        *(const volatile phy_u16 *)&phy_param.temp_code;

    if (p[OFF(ulp_code_init)] != 0)
        a0 = rom2_ulp_code_track(report);

    a0 = ((phy_word_call)g_phyFuns->phy_en_hw_set_freq)(a0);
    p[797] = 0;
    return a0;
}
