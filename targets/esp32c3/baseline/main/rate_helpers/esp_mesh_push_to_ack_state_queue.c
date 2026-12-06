/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_ack_state_mbox[12];

typedef int32_t (*queue_send_fn)(void *queue, void *item, uint32_t ticks);
typedef void (*log_write_fn)(unsigned level, const char *tag,
                            const char *format, ...);
typedef uint32_t (*log_timestamp_fn)(void);

uint32_t esp_mesh_push_to_ack_state_queue(uint32_t item)
{
    unsigned line;

    if (item == 0) {
        line = 761;
    } else {
        const uint8_t *p = mesh_ack_state_mbox;
        uint32_t queue = (uint32_t)p[0]
                       | ((uint32_t)p[1] << 8)
                       | ((uint32_t)p[2] << 16)
                       | ((uint32_t)p[3] << 24);

        if (queue != 0) {
            queue_send_fn send = (queue_send_fn)g_osi_funcs_p[27];
            return send((void *)(uintptr_t)queue,
                        (void *)(uintptr_t)item, 0) == 1 ? 0 : 0x400c;
        }

        line = 762;
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            log_write_fn write_log = (log_write_fn)osi[83];

            if (write_log != 0) {
                static const char tag[] = "mesh";
                log_timestamp_fn timestamp = (log_timestamp_fn)osi[85];
                int time = (int)timestamp();

                write_log(3, tag, "I (%d) %s: %s %u null args\n",
                          time, tag, "mesh_schedule.c", line);
            }
        }
    }

    return 0x4008;
}
