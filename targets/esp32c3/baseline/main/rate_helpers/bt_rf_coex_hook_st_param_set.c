/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern uint8_t coex_hook_wifi_sleep_flag[];
#include "btdm/variant.h"

#if BTDM_FLASH_VARIANT
/* The flash member numbers the same 4-entry int16 table CSWTCH.22
   (.LANCHOR4: 88 00 00 00 90 04 3e 02); CSWTCH.25 exists only in the IRAM
   member. */
extern uint8_t w57_rf_coexist_hook_CSWTCH_25[] __asm__("w59_rf_coexist_hook_LANCHOR4");
#else
extern uint8_t w57_rf_coexist_hook_CSWTCH_25[];
#endif
extern void **r_osi_funcs_p;

extern int ets_printf(const char *, ...);
extern int __popcountsi2(unsigned int);
extern uint32_t coex_hook_calc_aux_adv_dur(uint32_t, uint32_t);
extern uint32_t coex_hook_check_wifi_sleep(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint32_t (*wifi_sleep_set_fn)(uint32_t);

static inline uint16_t load_u16(const volatile void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline uint32_t load_u32(const volatile void *p)
{
    return *(const volatile alias_u32 *)p;
}

uint32_t bt_rf_coex_hook_st_param_set(uint32_t context, uint32_t state,
                                     uint32_t param)
{
    const volatile uint8_t *p = (const volatile uint8_t *)(uintptr_t)param;
    uint32_t flag = 0;

    switch (state) {
    case 1:
    case 3:
    case 5:
    case 6:
        flag = 1;
        break;

    case 2: {
        uint32_t count = p[8];
        if (count != 0)
            count = (uint8_t)__popcountsi2(count);

        uint32_t index = p[9];
        uint32_t repetitions = p[11];
        int32_t overhead = 0;
        if (index <= 3) {
            overhead = (int16_t)load_u16(
                w57_rf_coexist_hook_CSWTCH_25 + 2u * index);
        }

        uint32_t phy = p[10];
        uint32_t length = load_u16(p + 4);
        uint32_t duration = coex_hook_calc_aux_adv_dur(length, phy);
        duration += ((uint32_t)overhead + 150u) * count + 300u;

        if ((int32_t)duration > 50000) {
            flag = 1;
        } else if ((int32_t)duration > 6000) {
            uint32_t interval = load_u32(p);
            uint32_t limit = (uint8_t)(repetitions + 1u) * interval * 625u;
            flag = duration * 10u >= limit;
        }
        break;
    }

    case 4: {
        uint32_t phy = p[6];
        uint32_t length = load_u16(p + 4);
        uint32_t duration = coex_hook_calc_aux_adv_dur(length, phy);

        if ((int32_t)duration > 50000) {
            flag = 1;
        } else if ((int32_t)duration > 6000) {
            uint32_t interval = load_u32(p);
            /* Retail joins state 2's compare at +0x12e with s0 = 1250 and a5 = the
               interval (+0x166..+0x16e): no 625 factor here (Bug #70). */
            flag = duration * 10u >= interval * 1250u;
        }
        break;
    }

    case 7: {
        uint32_t mode = p[6];
        uint32_t factor = 1;
        if (mode == 0)
            factor = (uint16_t)(load_u16(p + 2) + 1u);

        uint32_t window = load_u16(p + 4);
        uint32_t duration = window * 625u;
        if (duration > 50000u) {
            flag = 1;
        } else {
            uint32_t interval = load_u16(p) * factor * 1250u;
            if (duration <= 6000u)
                flag = (int32_t)interval < 25001;
            else
                flag = (int32_t)(window * 6250u) >= (int32_t)interval;
        }

        if ((int32_t)load_u32(g_bt_plf_log_level) > 2) {
            uint32_t latency = load_u16(p + 2);
            uint32_t interval = load_u16(p);
            ets_printf("CHK: ACT %d, CONN mst %d, intv %d, ce %d, latency %d\n", context, mode, interval, window, latency);
        }
        break;
    }

    default:
        break;
    }

    int32_t log_level = (int32_t)load_u32(g_bt_plf_log_level);
    volatile uint8_t *flag_slot = (volatile uint8_t *)(
        (uintptr_t)coex_hook_wifi_sleep_flag + (state * 2u + 1u));
    *flag_slot = (uint8_t)flag;
    if (log_level > 2)
        ets_printf("CHK: st %d sleep %d\n", state, flag);

    uint32_t enable = coex_hook_check_wifi_sleep() != 0;
    if ((int32_t)load_u32(g_bt_plf_log_level) > 2)
        ets_printf(enable ? "SLP2\n" : "UNSLP2\n");

    return ((wifi_sleep_set_fn)r_osi_funcs_p[43])(enable);
}
