/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void *volatile llc_env[];
extern uint8_t r_ke_state_get(uint16_t task_id);
extern void r_ke_state_set(uint16_t task_id, uint8_t state);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t arg);
extern void r_llc_proc_timer_set(uint8_t link_id, uint8_t proc_id, bool enable);
extern void r_ke_msg_free(void *msg);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "llc.c", .LC0 of llc.o, exported by the archive rewrite. */
extern const char llc_file[] __asm__("w59_llc_LC0");

#define LLC_PROC_MAX 2u
/* A procedure is the parameter block of a kernel message (12-byte header). */
#define KE_MSG_HDR_SIZE 12u

void r_llc_proc_unreg(uint8_t link_id, uint8_t proc_id)
{
    const uint16_t task_id = (uint16_t)(((uint32_t)link_id << 8) | 1u);
    const uint8_t state = r_ke_state_get(task_id);
    uintptr_t *const procs = (uintptr_t *)llc_env[link_id];

    if (proc_id >= LLC_PROC_MAX)
        r_assert_param(link_id, proc_id, llc_file, 491);

    volatile uintptr_t *const slot = &procs[proc_id];
    if (*slot == 0)
        r_assert_param(link_id, proc_id, llc_file, 492);

    r_ble_log_internal_x1(UINT32_C(0x400f007a),
                          ((uint32_t)proc_id << 8) | link_id);
    r_llc_proc_timer_set(link_id, proc_id, false);
    r_ke_msg_free((void *)(*slot - KE_MSG_HDR_SIZE));
    *slot = 0;

    if (state != UINT8_MAX)
        r_ke_state_set(task_id, (uint8_t)(state & ~(UINT32_C(1) << proc_id)));
}
