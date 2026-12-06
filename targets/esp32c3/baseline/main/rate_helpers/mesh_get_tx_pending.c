/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_queue_count_fn)(void *);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static uint32_t mesh_tx_queue_handle(unsigned offset)
{
    return *(const volatile mesh_word_t *)(const void *)(mesh_tx_mbox + offset);
}

static uint32_t mesh_tx_pending_error(unsigned line)
{
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];
            if (log_write) {
                static const char tag[] = "mesh";
                uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                          (int)timestamp, tag, "mesh_schedule.c", line);
            }
        }
    }

    return 0x4008u;
}

uint32_t mesh_get_tx_pending(uint32_t address)
{
    static const unsigned offsets[] = {0, 12, 24, 60, 96};

    if (!address)
        return mesh_tx_pending_error(159u);

    uint32_t first_handle = mesh_tx_queue_handle(offsets[0]);
    if (!first_handle)
        return mesh_tx_pending_error(160u);

    for (unsigned i = 1; i < 5; ++i) {
        if (!mesh_tx_queue_handle(offsets[i]))
            return mesh_tx_pending_error(160u + i);
    }

    volatile mesh_word_t *out = (volatile mesh_word_t *)(uintptr_t)address;
    void **osi = g_osi_funcs_p;

    out[0] = 0;
    uint32_t count = ((mesh_queue_count_fn)osi[30])(
        (void *)(uintptr_t)first_handle);

    for (unsigned i = 1; i < 5; ++i) {
        osi = g_osi_funcs_p;
        out[i] = count;
        uint32_t handle = mesh_tx_queue_handle(offsets[i]);
        count = ((mesh_queue_count_fn)osi[30])((void *)(uintptr_t)handle);
    }

    out[5] = count;
    return 0;
}
