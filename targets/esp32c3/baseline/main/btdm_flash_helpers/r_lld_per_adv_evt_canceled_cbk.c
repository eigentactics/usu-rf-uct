/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern uint32_t r_assert_err(uint32_t condition, const char *file, int line);
extern uint32_t r_lld_per_adv_sched_hack(uint32_t activity_id);
extern const volatile uint8_t rwip_priority[];

/*
 * The disassembly identifies the assertion string only as the object-local
 * symbol .LC0; it does not show its contents. Export that exact string from
 * lld_per_adv.o under the link name below, or define it under that name after
 * extracting its bytes.
 */
extern const char lld_per_adv_cancel_assert_file[] __asm__("w59_lld_per_adv_LC0");

/* A uint32_t return preserves the RV32 a0 result of either tail callee. */
uint32_t r_lld_per_adv_evt_canceled_cbk(void *event)
{
    if (event == 0)
        return r_assert_err(0, lld_per_adv_cancel_assert_file, 999);

    volatile unsigned char *p = event;
    uint32_t high = p[83];
    uint32_t priority = p[22];
    uint32_t low = p[82];

    r_ble_log_internal_x1(UINT32_C(0x40440133),
                          low | (high << 8) | (priority << 16));

    if (p[83] != 0)
        (void)r_assert_err(0, lld_per_adv_cancel_assert_file, 989);

    priority = p[22];
    uint32_t increment = rwip_priority[0x13];
    uint32_t activity_id = p[82];

    p[22] = (uint8_t)(priority + increment);
    return r_lld_per_adv_sched_hack(activity_id);
}
