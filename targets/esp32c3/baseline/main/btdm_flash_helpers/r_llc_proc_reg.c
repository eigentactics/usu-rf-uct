/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * The listing does not include the contents of .LC0. Override this literal
 * with the original string if assertion-path diagnostics must match.
 */
#ifndef LLC_PROC_REG_ASSERT_FILE
#define LLC_PROC_REG_ASSERT_FILE "llc.c"
#endif

extern void *llc_env[];
extern uint32_t r_ke_state_get(uint32_t task_id);
extern void r_assert_param(uint32_t arg0, uint32_t arg1,
                           const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);

/* Model the raw a0 result forwarded by the original tail call. */
extern uint32_t r_ke_state_set(uint32_t task_id, uint32_t state);

uint32_t r_llc_proc_reg(uint32_t link_id, uint32_t proc_id, void *proc)
{
    const uint32_t task_id = (link_id << 8) | UINT32_C(1);
    const uint32_t state = r_ke_state_get(task_id);
    unsigned char *const env = llc_env[link_id];

    if (proc_id > 1)
        r_assert_param(link_id, proc_id, LLC_PROC_REG_ASSERT_FILE, 472);

    unsigned char *const slot = env + (proc_id << 2);
    void *previous;
    memcpy(&previous, slot, sizeof previous);

    if (previous != NULL)
        r_assert_param(link_id, proc_id, LLC_PROC_REG_ASSERT_FILE, 473);

    const unsigned char *const bytes = proc;
    const uint32_t packed = link_id | (proc_id << 8)
                          | ((uint32_t)bytes[4] << 16)
                          | ((uint32_t)bytes[5] << 24);
    r_ble_log_internal_x1(UINT32_C(0x400f0079), packed);

    memcpy(slot, &proc, sizeof proc);

    if (state == UINT32_C(255))
        r_assert_param(link_id, state, LLC_PROC_REG_ASSERT_FILE, 480);

    const uint32_t bit = UINT32_C(1) << (proc_id & UINT32_C(31));
    return r_ke_state_set(task_id, (state | bit) & UINT32_C(255));
}
