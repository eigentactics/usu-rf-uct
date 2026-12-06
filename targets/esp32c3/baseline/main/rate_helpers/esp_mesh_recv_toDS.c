/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_inited;
extern uint8_t g_is_mesh_started;
extern uint8_t mesh_tcpip_mbox[12];
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_stop_event_group;
extern void **g_osi_funcs_p;

extern void esp_mesh_flush_tcpip_queue(void);
extern uint32_t mesh_recv(void *from, void *to, void *data, int timeout_ms,
                          int *flag, void *opt, int opt_count,
                          uint32_t root_selector);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t (*mesh_set_bits_fn)(void *, uint32_t);
typedef uint32_t mesh_alias_u32 __attribute__((__may_alias__));

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh.c";

static void log_recv_error(const char *format, unsigned line)
{
    if (g_log_level <= 2u)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == 0 || osi[83] == 0)
        return;

    mesh_log_fn log = (mesh_log_fn)osi[83];
    int timestamp = (int)((mesh_timestamp_fn)osi[85])();

    if (line == 0)
        log(3u, mesh_tag, format, timestamp, mesh_tag);
    else
        log(3u, mesh_tag, format, timestamp, mesh_tag, mesh_file, line);
}

static uint32_t __attribute__((__used__, __noinline__))
recv_toDS_impl(void *from, void *to, void *data, int timeout_ms,
               int *flag, void *opt, int opt_count)
    __asm__("esp_mesh_recv_toDS_impl");

static uint32_t
recv_toDS_impl(void *from, void *to, void *data, int timeout_ms,
               int *flag, void *opt, int opt_count)
{
    if (g_is_mesh_inited == 0) {
        log_recv_error("I (%d) %s: mesh is not inited\n", 0);
        return 0x4002u;
    }

    if (g_is_mesh_started == 0) {
        log_recv_error("I (%d) %s: mesh is not started\n", 0);
        return 0x4004u;
    }

    unsigned line = 0;
    if (*(const mesh_alias_u32 *)(const void *)mesh_tcpip_mbox == 0)
        line = 1478;
    else if (from == 0)
        line = 1479;
    else if (to == 0)
        line = 1480;
    else if (data == 0)
        line = 1481;

    if (line != 0) {
        log_recv_error("I (%d) %s: %s %u null args\n", line);
        return 0x4008u;
    }

    uint32_t root = *(const unsigned char *)&g_mesh_is_root;
    if (root != 0)
        return mesh_recv(from, to, data, timeout_ms, flag, opt, opt_count, root);

    esp_mesh_flush_tcpip_queue();
    uint32_t group = g_mesh_stop_event_group;
    if (group != 0) {
        mesh_set_bits_fn set_bits = (mesh_set_bits_fn)g_osi_funcs_p[33];
        (void)set_bits((void *)(uintptr_t)group, 32u);
    }

    return 0x4006u;
}

/* The supplied declaration has no parameters, but the RV32 entry consumes
 * a0-a6. Tail-transfer before a C prologue can change those registers. */
__attribute__((__naked__))
uint32_t esp_mesh_recv_toDS(void)
{
    __asm__("tail esp_mesh_recv_toDS_impl");
}
