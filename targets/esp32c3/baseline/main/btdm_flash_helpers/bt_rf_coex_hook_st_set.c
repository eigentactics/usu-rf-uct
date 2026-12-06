/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * Bind these aliases to the original shared storage. If the archive's
 * .LANCHOR symbols are local, expose them at their original addresses
 * when linking this replacement; do not allocate new copies.
 */
extern volatile uint8_t group_for_hook[] __asm__("w59_rf_coexist_hook_LANCHOR5");
extern volatile uint8_t schedule_for_group[] __asm__("w59_rf_coexist_hook_LANCHOR1");
extern volatile uint8_t hook_state_bytes[] __asm__("w59_rf_coexist_hook_LANCHOR3");
extern volatile uint16_t group_masks[] __asm__("w59_rf_coexist_hook_LANCHOR0");
extern volatile uint16_t active_mask __asm__("w59_rf_coexist_hook_LANCHOR2");

typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*wifi_sleep_fn)(uint32_t);
typedef void (*schedule_bit_fn)(uint32_t, int32_t);

struct osi_coex_slots {
    uint8_t reserved0[172];
    wifi_sleep_fn set_wifi_sleep;
    uint8_t reserved1[8];
    schedule_bit_fn set_schedule_bit;
    schedule_bit_fn clear_schedule_bit;
};

_Static_assert(offsetof(struct osi_coex_slots, set_wifi_sleep) == 172,
               "incorrect Wi-Fi sleep slot offset");
_Static_assert(offsetof(struct osi_coex_slots, set_schedule_bit) == 184,
               "incorrect schedule set slot offset");
_Static_assert(offsetof(struct osi_coex_slots, clear_schedule_bit) == 188,
               "incorrect schedule clear slot offset");

extern const volatile struct osi_coex_slots *volatile r_osi_funcs_p;
extern int coex_hook_check_wifi_sleep(void);
extern int coex_hook_check_coex_schm_st(uint32_t schedule);

uint32_t bt_rf_coex_hook_st_set(uint32_t bit_index, uint32_t hook,
                               uint32_t state)
{
    if (hook > 8u)
        return bit_index;

    hook_state_bytes[2u * hook] = (uint8_t)state;

    uint32_t group = group_for_hook[hook];
    uint32_t schedule = schedule_for_group[group];
    uint16_t old_group_mask = group_masks[group];
    const volatile struct osi_coex_slots *osi = r_osi_funcs_p;

    if (hook == 8u) {
        if (state == 0u) {
            volatile alias_u32 *words = (volatile alias_u32 *)group_masks;
            words[0] = 0;
            words[1] = 0;
            group_masks[4] = 0;

            schedule_bit_fn clear = osi->clear_schedule_bit;
            active_mask = 0;
            clear(1u, -1);
        }
    } else {
        uint16_t old_active_mask = active_mask;
        /* RV32 SLL uses only the low five bits of the shift count. */
        uint16_t bit = (uint16_t)(UINT32_C(1) << (bit_index & 31u));

        if (state == 1u) {
            uint16_t new_active_mask = (uint16_t)(old_active_mask | bit);
            uint16_t new_group_mask = (uint16_t)(old_group_mask | bit);
            int blocked = coex_hook_check_coex_schm_st(schedule);

            active_mask = new_active_mask;
            group_masks[group] = new_group_mask;
            if (blocked == 0)
                osi->set_schedule_bit(1u, (int32_t)schedule);
        } else {
            group_masks[group] = (uint16_t)(old_group_mask & ~bit);
            active_mask = (uint16_t)(old_active_mask & ~bit);

            int blocked = coex_hook_check_coex_schm_st(schedule);
            if (old_group_mask != 0u && blocked == 0)
                osi->clear_schedule_bit(1u, (int32_t)schedule);
        }
    }

    int sleeping = coex_hook_check_wifi_sleep();
    return r_osi_funcs_p->set_wifi_sleep(sleeping != 0);
}
