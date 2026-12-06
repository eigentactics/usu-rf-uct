/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* RV32 ABI: each environment slot and each procedure slot is one word. */
typedef void *llc_slot_t __attribute__((__may_alias__));

extern llc_slot_t volatile llc_env[];
extern void r_llc_llcp_trans_timer_set(uint32_t link_id, uint32_t proc_id,
                                      uint32_t enable);
extern void r_ble_log_internal_x1(uint32_t event, uint32_t value);
extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "llc.c", .LC0 of llc.o, exported by the archive rewrite. */
extern const char llc_file[] __asm__("w59_llc_LC0");

/* Procedure timer states (byte 6 of a procedure). */
enum {
    LLC_PROC_TIMER_IDLE = 0,
    LLC_PROC_TIMER_RUNNING = 1,
    LLC_PROC_TIMER_PAUSED = 2,
    LLC_PROC_TIMER_PAUSED_IDLE = 3,
};

#define LLC_PROC_MAX 2u

void r_llc_proc_timer_pause_set(uint32_t link_id, uint32_t proc_id,
                               uint32_t pause)
{
    void *initial_env = llc_env[link_id];

    if (proc_id >= LLC_PROC_MAX)
        r_assert_param(link_id, proc_id, llc_file, 651);

    if (initial_env == 0)
        return;

    llc_slot_t *slots = llc_env[link_id];
    unsigned char *proc = slots[proc_id];
    if (proc == 0)
        return;

    volatile unsigned char *state = proc + 6;
    switch (*state) {
    case LLC_PROC_TIMER_IDLE:
        if (pause != 0)
            *state = LLC_PROC_TIMER_PAUSED_IDLE;
        break;
    case LLC_PROC_TIMER_RUNNING:
        if (pause != 0) {
            *state = LLC_PROC_TIMER_PAUSED;
            r_llc_llcp_trans_timer_set(link_id, proc_id, 0);
        }
        break;
    case LLC_PROC_TIMER_PAUSED:
        if (pause == 0) {
            *state = LLC_PROC_TIMER_RUNNING;
            r_llc_llcp_trans_timer_set(link_id, proc_id, 1);
        }
        break;
    case LLC_PROC_TIMER_PAUSED_IDLE:
        if (pause == 0)
            *state = LLC_PROC_TIMER_IDLE;
        break;
    default:
        /* Byte 4 is the procedure type. */
        r_assert_param(proc[4], *state, llc_file, 703);
        break;
    }

    /* Reload after the timer call, which can modify the procedure state. */
    uint32_t final_state = *state;
    r_ble_log_internal_x1(UINT32_C(0x400f007c),
                          (final_state << 24) | (pause << 16) |
                          (proc_id << 8) | link_id);
}
