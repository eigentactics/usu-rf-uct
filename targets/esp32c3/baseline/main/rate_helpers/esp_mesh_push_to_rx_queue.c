/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_rx_mbox[12];

typedef uint32_t rx_mbox_word_t __attribute__((__may_alias__));

typedef uint32_t (*queue_count_fn)(void *);
typedef int32_t (*queue_send_fn)(void *, const void *, uint32_t);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

static inline void *rx_queue_handle(void)
{
    return (void *)(uintptr_t)*(const rx_mbox_word_t *)(const void *)mesh_rx_mbox;
}

static uint32_t rx_invalid_argument(unsigned line)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn write_log = (log_write_fn)osi[83];
            if (write_log != 0) {
                static const char tag[] = "mesh";
                static const char file[] = "mesh_wifi.c";
                static const char format[] = "I (%d) %s: %s %u null args\n";

                uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                write_log(3u, tag, format, (int)timestamp, tag, file, line);
            }
        }
    }
    return UINT32_C(0x4008);
}

uint32_t esp_mesh_push_to_rx_queue(uint32_t);

/*
 * The machine code also consumes the incoming a1 as the queue-send timeout.
 * Bind a two-parameter C definition to the exported symbol so the compiler
 * captures a1 at entry, before calling the queue-count callback.
 */
uint32_t mesh_push_to_rx_queue_entry(uint32_t item, uint32_t wait_ticks)
    __asm__("esp_mesh_push_to_rx_queue");

uint32_t mesh_push_to_rx_queue_entry(uint32_t item, uint32_t wait_ticks)
{
    if (item == 0u)
        return rx_invalid_argument(86u);

    void *queue = rx_queue_handle();
    if (queue == 0)
        return rx_invalid_argument(87u);

    queue_count_fn count = (queue_count_fn)g_osi_funcs_p[30];
    if (count(queue) > 63u)
        return UINT32_C(0x400d);

    void **osi = g_osi_funcs_p;
    queue = rx_queue_handle();
    queue_send_fn send = (queue_send_fn)osi[27];

    return send(queue, (const void *)(uintptr_t)item, wait_ticks) == 1
        ? UINT32_C(0)
        : UINT32_C(0x400c);
}
