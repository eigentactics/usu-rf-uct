/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_llc_proc_get(uint32_t link_id, uint32_t proc_id);
extern uint32_t r_llc_proc_state_get(void *proc);
extern void r_llc_proc_state_set(void *proc, uint32_t link_id, uint32_t state);
extern void r_llc_llcp_state_set(uint32_t link_id, uint32_t direction,
                                 uint32_t state);
extern uintptr_t r_llc_proc_timer_set(uint32_t link_id, uint32_t proc_id,
                                      uint32_t enable);
extern void r_llc_proc_timer_pause_set(uint32_t link_id, uint32_t proc_id,
                                       uint32_t pause);
extern void llc_ll_terminate_ind_pdu_send(uint32_t link_id, uint32_t reason);
extern void r_llc_disconnect(uint32_t link_id, uint32_t reason,
                             uint32_t immediate);
extern uintptr_t r_llc_proc_unreg(uint32_t link_id, uint32_t proc_id);
extern void r_ble_log_internal_x1(uint32_t code, uint32_t value);
extern void r_assert_param(uint32_t arg0, uint32_t arg1, const char *file,
                           uint32_t line);

extern void *volatile llc_env[];

/*
 * The disassembly gives the relocation to .LC0, but not its contents.
 * Override this expression with the recovered string or a reference to
 * the original object if exact diagnostic data is required.
 */
#ifndef LLC_DISCONNECT_ASSERT_FILE
#define LLC_DISCONNECT_ASSERT_FILE "llc_disconnect.c"
#endif

/* uintptr_t forwards the RV32 a0 value from either terminal call. */
uintptr_t r_llc_disconnect_proc_continue(uint32_t link_id, uint32_t status)
{
    void *proc = r_llc_proc_get(link_id, 0);
    volatile unsigned char *env = llc_env[link_id];
    const volatile unsigned char *proc_bytes = proc;

    if (status == 0) {
        uint32_t state = r_llc_proc_state_get(proc);

        if (state == 0) {
            r_llc_llcp_state_set(link_id, 2, 3);
            env[71] = proc_bytes[9];
            r_llc_proc_timer_set(link_id, 1, 0);
            env[70] = proc_bytes[9];
            llc_ll_terminate_ind_pdu_send(link_id, proc_bytes[8]);
            r_llc_proc_state_set(proc, link_id, 1);
            r_llc_proc_timer_pause_set(link_id, 0, 0);
            return r_llc_proc_timer_set(link_id, 0, 1);
        }

        if (state == 1) {
            r_llc_disconnect(link_id, proc_bytes[9], 1);
        } else {
            state = r_llc_proc_state_get(proc);
            r_ble_log_internal_x1(UINT32_C(0x804f0092),
                                  (state << 8) | link_id);
            state = r_llc_proc_state_get(proc);
            r_assert_param(link_id, state, LLC_DISCONNECT_ASSERT_FILE, 194);
        }
    }

    return r_llc_proc_unreg(link_id, 0);
}
