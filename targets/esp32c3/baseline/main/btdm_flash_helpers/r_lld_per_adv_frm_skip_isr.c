/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t *lld_per_adv_env[];
extern const volatile uint8_t rwip_priority[];

extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_sch_arb_remove(void *element, uint32_t flag);
extern void *r_ke_msg_alloc(uint32_t id, uint32_t dest, uint32_t src,
                           uint32_t length);
extern void r_ke_msg_send(void *message);

/* These declarations capture the raw RV32 a0 result of the original
 * tail calls, regardless of whether the SDK prototypes expose a result. */
extern uint32_t r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern uint32_t r_lld_per_adv_cleanup(uint32_t index);
extern uint32_t r_lld_per_adv_sched_hack(uint32_t handle);

/* The disassembly does not include the bytes at .LC0. If that symbol is
 * local, export an alias for the original literal and define
 * LLD_PER_ADV_LC0_SYMBOL to the alias name as a quoted string. */
#ifndef LLD_PER_ADV_LC0_SYMBOL
#define LLD_PER_ADV_LC0_SYMBOL "w59_lld_per_adv_LC0"
#endif
extern const char lld_per_adv_assert_file[] __asm__(LLD_PER_ADV_LC0_SYMBOL);

uint32_t r_lld_per_adv_frm_skip_isr(uint32_t index)
{
    uint8_t *env_base = lld_per_adv_env[index];
    volatile uint8_t *env = env_base;

    if (env_base == 0)
        return r_assert_err(0, lld_per_adv_assert_file, 1166);

    uint32_t state = env[83];
    uint32_t priority = env[22];
    r_ble_log_internal_x1(UINT32_C(0x40440134),
                          (priority << 16) | (state << 8) | index);

    if ((uint8_t)(env[83] - 1u) > 1u)
        (void)r_assert_err(0, lld_per_adv_assert_file, 1138);

    r_sch_arb_remove(env_base, 1);

    if (env[83] == 2u) {
        void *message = r_ke_msg_alloc(520, 0, 255, 2);
        volatile uint8_t *payload = message;
        uint8_t handle = env[82];

        payload[1] = 0;
        payload[0] = handle;
        r_ke_msg_send(message);
        return r_lld_per_adv_cleanup(index);
    }

    priority = env[22];
    uint32_t increment = rwip_priority[19];
    uint32_t handle = env[82];
    env[22] = (uint8_t)(priority + increment);
    return r_lld_per_adv_sched_hack(handle);
}
