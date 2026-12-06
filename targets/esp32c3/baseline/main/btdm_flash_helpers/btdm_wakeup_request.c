/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct btdm_osi_table {
    uint8_t reserved_0[20];
    void (*enter_critical)(void);
    void (*leave_critical)(void);
    uint8_t reserved_28[112];
    uint32_t (*convert_delta)(uint32_t delta, uint32_t mode);
};

_Static_assert(offsetof(struct btdm_osi_table, enter_critical) == 20, "OSI ABI");
_Static_assert(offsetof(struct btdm_osi_table, leave_critical) == 24, "OSI ABI");
_Static_assert(offsetof(struct btdm_osi_table, convert_delta) == 140, "OSI ABI");

extern const volatile struct btdm_osi_table *volatile r_osi_funcs_p;
extern uint32_t btdm_get_power_state_impl(void);
extern void r_ble_log_internal_x3(const char *format, uint32_t delta,
                                  uint32_t control, uint32_t power_state);

void btdm_wakeup_request(void)
{
    volatile uint32_t *const regs =
        (volatile uint32_t *)(uintptr_t)0x60042000u;

    r_osi_funcs_p->enter_critical();
    const uint32_t power_state = btdm_get_power_state_impl();

    if ((uint8_t)(power_state - 1u) <= 1u) {
        const uint32_t control = regs[0];
        const volatile struct btdm_osi_table *const osi = r_osi_funcs_p;

        if ((control & 0x8000u) != 0u) {
            const uint32_t first = regs[1];
            const uint32_t second = regs[2];
            const uint32_t delta = first - second;

            if (osi->convert_delta(delta, 0u) > 200u) {
                const uint32_t current_control = regs[0];
                regs[0] = current_control | 0x10u;
                const uint32_t readback = regs[0];

                r_ble_log_internal_x3(
                    (const char *)(uintptr_t)0x400b0241u,
                    delta, readback, power_state);
            }
        }
    }

    r_osi_funcs_p->leave_critical();
}
