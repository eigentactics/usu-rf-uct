/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint8_t mesh_myself_mbox[12];
extern uint32_t g_mesh_xon_cfg_qsize;
extern uint32_t s_extra_toSelf_qsize;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                       const char *, uint32_t);

typedef void (*mesh_log_write_fn)(uint32_t, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef uint32_t (*mesh_queue_waiting_fn)(void *);
typedef int32_t (*mesh_queue_send_fn)(void *, void *, uint32_t);

static const char mesh_log_strings[] =
    "mesh\0\0\0\0"
    "I (%d) %s: mesh is not started\n\0"
    "mesh.c\0\0"
    "I (%d) %s: %s %u null args\n";

static const char mesh_push_function_name[] = "esp_mesh_push_to_myself_queue";

static uint32_t mesh_load_le32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static unsigned char *mesh_load_ptr(const void *address)
{
    return (unsigned char *)(uintptr_t)mesh_load_le32(address);
}

static void mesh_push_log(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    mesh_log_write_fn write_log = (mesh_log_write_fn)osi[83];
    if (write_log == 0)
        return;

    uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
    if (line == 0) {
        write_log(3, mesh_log_strings, mesh_log_strings + 8,
                  (int32_t)timestamp, mesh_log_strings);
    } else {
        write_log(3, mesh_log_strings, mesh_log_strings + 0x30,
                  (int32_t)timestamp, mesh_log_strings,
                  mesh_log_strings + 0x28, line);
    }
}

static uint32_t mesh_pending_key(const unsigned char *header)
{
    if ((mesh_load_le32(header + 18) & 0x0100c000u) != 0x01000000u)
        return 0;

    uint32_t key = mesh_load_le32(header + 38);
    return key == 0x0fffffffu ? 0 : key;
}

uint32_t esp_mesh_push_to_myself_queue(void *item, void *wait,
                                      uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (!g_is_mesh_started) {
        mesh_push_log(0);
        return 0x4004;
    }
    if (item == 0) {
        mesh_push_log(1909);
        return 0x4008;
    }
    if (mesh_load_ptr(mesh_myself_mbox) == 0) {
        mesh_push_log(1910);
        return 0x4008;
    }

    unsigned char *packet = mesh_load_ptr(item);
    const unsigned char *header = mesh_load_ptr(packet);
    if (header == 0) {
        mesh_push_log(1912);
        return 0x4008;
    }

    if (mesh_load_le32(packet + 40) & 4u) {
        ++s_extra_toSelf_qsize;
    } else {
        uint32_t key = mesh_pending_key(header);
        if (key != 0 &&
            esp_mesh_txupQ_pending(packet, 1, key,
                                   mesh_push_function_name, 1945) != 0)
            return 0x4014;
    }

    mesh_queue_waiting_fn waiting = (mesh_queue_waiting_fn)g_osi_funcs_p[30];
    uint32_t count = waiting(mesh_load_ptr(mesh_myself_mbox));
    uint32_t limit = g_mesh_xon_cfg_qsize + s_extra_toSelf_qsize;
    uint32_t result = 0x400d;

    if (count < limit) {
        mesh_queue_send_fn send = (mesh_queue_send_fn)g_osi_funcs_p[27];
        if (send(mesh_load_ptr(mesh_myself_mbox), item,
                 (uint32_t)(uintptr_t)wait) == 1)
            return 0;
        result = 0x400c;
    }

    packet = mesh_load_ptr(item);
    if ((mesh_load_le32(packet + 40) & 4u) == 0) {
        uint32_t key = mesh_pending_key(header);
        if (key != 0)
            (void)esp_mesh_txupQ_pending(packet, 0, key,
                                        mesh_push_function_name, 1977);
    }

    return result;
}
