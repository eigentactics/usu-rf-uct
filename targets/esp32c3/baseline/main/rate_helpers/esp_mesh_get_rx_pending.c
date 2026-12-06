/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_tcpip_mbox[12];
extern uint8_t mesh_myself_mbox[12];

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_queue_count_fn)(void *);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char rx_pending_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

static void rx_pending_log(unsigned line)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    mesh_log_fn log_write = (mesh_log_fn)osi[83];
    if (log_write == 0)
        return;

    mesh_timestamp_fn timestamp = (mesh_timestamp_fn)osi[85];
    int time = (int)timestamp();
    const char *tag = rx_pending_log_strings;

    if (line == 0u)
        log_write(3u, tag, tag + 8, time, tag);
    else
        log_write(3u, tag, tag + 48, time, tag, tag + 40, line);
}

static void *rx_pending_queue(const uint8_t *mbox)
{
    return (void *)(uintptr_t)*(const mesh_word_t *)mbox;
}

uint32_t esp_mesh_get_rx_pending(void *out, void *unused1,
                                 uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    if (g_is_mesh_started == 0) {
        rx_pending_log(0u);
        return 0x4004u;
    }
    if (out == 0) {
        rx_pending_log(145u);
        return 0x4008u;
    }

    void *tcpip = rx_pending_queue(mesh_tcpip_mbox);
    if (tcpip == 0) {
        rx_pending_log(146u);
        return 0x4008u;
    }
    if (rx_pending_queue(mesh_myself_mbox) == 0) {
        rx_pending_log(147u);
        return 0x4008u;
    }

    mesh_word_t *pending = out;
    mesh_queue_count_fn count = (mesh_queue_count_fn)g_osi_funcs_p[30];
    pending[0] = count(tcpip);

    void *myself = rx_pending_queue(mesh_myself_mbox);
    uint32_t self_pending = 0;
    if (myself != 0) {
        count = (mesh_queue_count_fn)g_osi_funcs_p[30];
        self_pending = count(myself);
    }
    pending[1] = self_pending;

    return 0;
}
