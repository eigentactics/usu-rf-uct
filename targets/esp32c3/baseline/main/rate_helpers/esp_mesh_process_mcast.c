/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern void **g_osi_funcs_p;

extern uint32_t is_mesh_child(const void *);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_mcast_cover_node(void *, uint32_t, uint32_t,
                                         uint32_t *);
extern uint32_t esp_mesh_delivery_toSelf(void *, uint32_t);
extern uint32_t mesh_process_mcast_cover_node(void *, uint32_t);

typedef void (*mesh_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static uint32_t mesh_load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void mesh_mcast_log(int line)
{
    static const char tag[] = "mesh";
    void **osi;
    mesh_log_fn log;
    uint32_t timestamp;

    if (g_log_level <= 2)
        return;

    osi = g_osi_funcs_p;
    if (osi == 0)
        return;

    log = (mesh_log_fn)osi[332 / 4];
    if (log == 0)
        return;

    timestamp = ((mesh_timestamp_fn)osi[340 / 4])();
    if (line == 0) {
        log(3, tag, "I (%d) %s: mesh is not started\n",
            (int)timestamp, tag);
    } else {
        log(3, tag, "I (%d) %s: %s %u null args\n",
            (int)timestamp, tag, "mesh_main.c", (unsigned)line);
    }
}

uint32_t esp_mesh_process_mcast(void *packet, void *arg1,
                                uint32_t arg2, uint32_t arg3)
{
    const unsigned char *p = packet;
    const unsigned char *frame;
    uint32_t frame_addr;
    uint32_t cover_mode = 6;
    uint32_t cover_result;
    unsigned direction;

    (void)arg1;
    (void)arg2;
    (void)arg3;

    if (!g_is_mesh_started) {
        mesh_mcast_log(0);
        return 0x4004u;
    }

    cover_result = 0;
    if (p == 0) {
        mesh_mcast_log(647);
        return 0x4008u;
    }

    frame_addr = mesh_load_le32(p);
    if (frame_addr == 0) {
        mesh_mcast_log(648);
        return 0x4008u;
    }

    direction = p[18];
    if (direction > 3)
        return 0x4013u;

    if (direction == 0) {
        frame = (const unsigned char *)(uintptr_t)frame_addr;
        if (is_mesh_child(frame + 28))
            return 0x4015u;
        if (!(mesh_load_le32(p + 40) & 1u) &&
            esp_mesh_match_self(frame + 28))
            return 0x4015u;
    } else if (*(const unsigned char *)&g_mesh_is_root == 0) {
        cover_mode = 14;
    }

    (void)esp_mesh_mcast_cover_node(packet, cover_mode, 0, &cover_result);
    if (cover_result == 0)
        return 0x400fu;
    if (cover_result == 2)
        return esp_mesh_delivery_toSelf(packet, cover_result);
    return mesh_process_mcast_cover_node(packet, cover_result);
}
