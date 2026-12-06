/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_xon_cfg_qsize;
extern void **g_osi_funcs_p;
extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_xon[16];

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint32_t (*mesh_queue_count_fn)(void *);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static uint32_t mesh_read_word(const uint8_t *p)
{
    return *(const volatile mesh_word_t *)p;
}

static uint32_t mesh_waiting_at(size_t offset)
{
    uint32_t handle = mesh_read_word(mesh_tx_mbox + offset);
    if (handle == 0)
        return 0;

    mesh_queue_count_fn count = (mesh_queue_count_fn)g_osi_funcs_p[120 / 4];
    return count((void *)(uintptr_t)handle);
}

uint32_t mesh_print_txQ_waiting(void)
{
    static const char tag[] = "mesh";
    static const char format[] =
        "I (%d) %s: [TXQ]<max:%d>up(%d, be:%d), down(%d, be:%d), "
        "mgmt:%d, xon(req:%d, rsp:%d), bcast:%d, "
        "wnd(%d, parent:%02x:%02x:%02x:%02x:%02x:%02x)\n";

    if (g_log_level <= 2u)
        return 0;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return 0;

    mesh_log_fn log_write = (mesh_log_fn)osi[332 / 4];
    if (log_write == NULL)
        return 0;

    mesh_timestamp_fn get_timestamp = (mesh_timestamp_fn)osi[340 / 4];
    uint32_t timestamp = get_timestamp();
    uint32_t max = g_mesh_xon_cfg_qsize;

    uint32_t up_be = mesh_waiting_at(0);
    uint32_t down = mesh_waiting_at(12);
    uint32_t down_be = mesh_waiting_at(24);
    uint32_t mgmt = mesh_waiting_at(60);
    uint32_t req = mesh_waiting_at(72);
    uint32_t rsp = mesh_waiting_at(84);
    uint32_t bcast = mesh_waiting_at(96);

    const volatile uint8_t *xon = mesh_xon;
    unsigned p5 = xon[13];
    unsigned p4 = xon[12];
    unsigned p3 = xon[11];
    unsigned p2 = xon[10];
    unsigned p1 = xon[9];
    unsigned p0 = xon[8];
    uint32_t wnd = mesh_read_word(mesh_xon);

    log_write(3u, tag, format, (int)timestamp, tag, (int)max,
              0, (int)up_be, (int)down, (int)down_be, (int)mgmt,
              (int)req, (int)rsp, (int)bcast, (int)wnd,
              p0, p1, p2, p3, p4, p5);
    return 0;
}
