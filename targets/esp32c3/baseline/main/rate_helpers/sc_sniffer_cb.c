/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *psni_info;
extern uint32_t sc_v2_lock_start;
extern void **g_osi_funcs_p;
extern void *SC_TAG;

extern uint32_t sc_recv_callback(uint32_t, uint32_t, uint32_t);
extern uint32_t sc_os_get_time_ms(void);
extern void sc_restart_switch_channel(void);

typedef void (*sc_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*sc_log_timestamp_fn)(void);

uint32_t sc_sniffer_cb(uint32_t a0, uint32_t a1, uint32_t a2)
{
    uint32_t result = sc_recv_callback(a0, a1, a2);

    if (*(const unsigned char *)psni_info != 1)
        return result;

    if ((uint32_t)(result - 2u) <= 3u) {
        sc_v2_lock_start = sc_os_get_time_ms();
        return result;
    }

    uint32_t start = sc_v2_lock_start;
    uint32_t now = sc_os_get_time_ms();

    if ((uint32_t)(now - start) > 5000u) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            sc_log_fn log_write = (sc_log_fn)osi[83];

            if (log_write != 0) {
                const char *tag = SC_TAG;
                sc_log_timestamp_fn log_timestamp =
                    (sc_log_timestamp_fn)osi[85];
                uint32_t timestamp = log_timestamp();
                const char *message_tag = SC_TAG;

                log_write(3, tag, "I (%d) %s: start scanning again\n",
                          (int32_t)timestamp, message_tag);
            }
        }

        sc_restart_switch_channel();
    }

    return result;
}
