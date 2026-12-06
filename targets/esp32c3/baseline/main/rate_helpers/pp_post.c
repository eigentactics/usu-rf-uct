/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pp.h"

extern void *g_intr_lock_mux;
extern void *xphyQueue;
/* Signals already posted and not yet handled, per signal number. */
extern uint8_t pp_sig_cnt[33];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Signals 6-8 may be posted again while one is pending; 13 is never
   counted. Signals above 17 are posted from an ISR. */
#define PP_SIG_REPOST_FIRST 6u
#define PP_SIG_REPOST_LAST 8u
#define PP_SIG_UNCOUNTED 13u
#define PP_SIG_LAST_TASK 17u

/* Returns 0 when the message was queued, 1 when it was dropped. */
uint32_t __attribute__((section(".iram1.66")))
pp_post(uint32_t signal, uint32_t parameter)
{
    uint32_t message[2] = { signal, parameter };
    int32_t task_woken = 0;
    uint32_t lock_state = g_osi_funcs_p->_wifi_int_disable(g_intr_lock_mux);
    volatile uint8_t *count = &pp_sig_cnt[signal];

    if (*count != 0) {
        if (signal < PP_SIG_REPOST_FIRST || signal > PP_SIG_REPOST_LAST) {
            g_osi_funcs_p->_wifi_int_restore(g_intr_lock_mux, lock_state);
            return 0;
        }
    }

    if (signal != PP_SIG_UNCOUNTED)
        *count = (uint8_t)(*count + 1u);

    g_osi_funcs_p->_wifi_int_restore(g_intr_lock_mux, lock_state);

    if (signal > PP_SIG_LAST_TASK) {
        int32_t result = g_osi_funcs_p->_queue_send_from_isr(
            xphyQueue, message, &task_woken);

        if (task_woken != 0)
            g_osi_funcs_p->_task_yield_from_isr();

        return result != 1;
    }

    if (signal == PP_SIG_UNCOUNTED) {
        if (g_osi_funcs_p->_queue_msg_waiting(xphyQueue) > 149u)
            return 1;

        if (pTxRx->sig_space_used > PP_SIG_SPACE_MAX - 2u)
            return 1;
    }

    struct wifi_osi_funcs *osi = g_osi_funcs_p;
    void *queue = xphyQueue;
    int32_t (*send)(void *, void *, uint32_t) = osi->_queue_send;
    uint32_t timeout = (uint32_t)osi->_task_ms_to_tick(10u);

    if (send(queue, message, timeout) == 1)
        return 0;

    wifi_log(6u, 2048u, 2u, "pp task q full: s=%d p=%x\n", signal, parameter);
    return 1;
}
