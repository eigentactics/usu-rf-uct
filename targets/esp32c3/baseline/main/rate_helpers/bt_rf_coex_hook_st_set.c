/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_hook_wifi_sleep_flag[];
extern uint8_t coex_hook_st_group_tab[];
extern uint8_t coex_hook_st_group_to_coex_schm_st_tab[];
extern uint8_t s_ble_st_group_map[];
extern uint8_t coex_hook_act_id_map[];
extern void **r_osi_funcs_p;

extern uint32_t coex_hook_check_coex_schm_st(uint32_t);
extern uint32_t coex_hook_check_wifi_sleep(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef void (*coex_status_hook)(uint32_t, uint32_t);
typedef uint32_t (*wifi_sleep_hook)(uint32_t);

uint32_t bt_rf_coex_hook_st_set(uint32_t act_id, uint32_t state,
                               uint32_t value)
{
    if (state > 8)
        return act_id;

    ((volatile uint8_t *)coex_hook_wifi_sleep_flag)[2 * state] =
        (uint8_t)value;

    uint32_t group = ((const volatile uint8_t *)coex_hook_st_group_tab)[state];
    uint32_t scheme_state =
        ((const volatile uint8_t *)coex_hook_st_group_to_coex_schm_st_tab)[group];
    volatile alias_u16 *group_map =
        (volatile alias_u16 *)(s_ble_st_group_map + 2 * group);
    uint16_t old_group = *group_map;
    void *volatile *osi = *(void **volatile *)&r_osi_funcs_p;

    if (state == 8) {
        if (value == 0) {
            *(volatile alias_u32 *)(s_ble_st_group_map + 0) = 0;
            *(volatile alias_u32 *)(s_ble_st_group_map + 4) = 0;
            *(volatile alias_u16 *)(s_ble_st_group_map + 8) = 0;

            coex_status_hook clear = (coex_status_hook)osi[47];
            *(volatile alias_u16 *)coex_hook_act_id_map = 0;
            clear(1, UINT32_MAX);
        }
    } else {
        volatile alias_u16 *act_map =
            (volatile alias_u16 *)coex_hook_act_id_map;
        uint16_t old_acts = *act_map;
        uint32_t bit = UINT32_C(1) << (act_id & 31u);

        if (value == 1) {
            uint32_t was_set = coex_hook_check_coex_schm_st(scheme_state);
            *act_map = (uint16_t)(old_acts | bit);
            *group_map = (uint16_t)(old_group | bit);
            if (was_set == 0)
                ((coex_status_hook)osi[46])(1, scheme_state);
        } else {
            *group_map = (uint16_t)(old_group & ~bit);
            *act_map = (uint16_t)(old_acts & ~bit);
            uint32_t is_set = coex_hook_check_coex_schm_st(scheme_state);
            if (old_group != 0 && is_set == 0)
                ((coex_status_hook)osi[47])(1, scheme_state);
        }
    }

    uint32_t sleep = coex_hook_check_wifi_sleep();
    void *volatile *current_osi = *(void **volatile *)&r_osi_funcs_p;
    return ((wifi_sleep_hook)current_osi[43])(sleep != 0);
}
