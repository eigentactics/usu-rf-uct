/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern uint32_t g_mesh_stop_event_group;
extern void **g_osi_funcs_p;
extern void esp_mesh_free_context(void *, const char *, int);

typedef int (*mesh_queue_op_t)(void *, void *, uint32_t);
typedef uint32_t (*mesh_event_wait_t)(void *, uint32_t, int, int, uint32_t);
typedef void (*mesh_log_t)(int, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_t)(void);

enum {
    MESH_OSI_QUEUE_SEND = 112 / 4,
    MESH_OSI_QUEUE_RECV = 116 / 4,
    MESH_OSI_EVENT_WAIT = 140 / 4,
    MESH_OSI_LOG = 332 / 4,
    MESH_OSI_LOG_TIMESTAMP = 340 / 4
};

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh.c";

static uint32_t mesh_load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t mesh_stop_recv(uint32_t to_ds, void *arg)
{
    const unsigned char *params = arg;
    void *queue = (void *)(uintptr_t)mesh_load_le32(params);
    void *ctx = NULL;
    void **osi;
    mesh_log_t log;
    const char *recv_name;

    if (queue == NULL) {
        if (g_log_level > 2) {
            osi = g_osi_funcs_p;
            if (osi != NULL && (log = (mesh_log_t)osi[MESH_OSI_LOG]) != NULL) {
                uint32_t timestamp =
                    ((mesh_log_timestamp_t)osi[MESH_OSI_LOG_TIMESTAMP])();
                log(3, mesh_tag, "I (%d) %s: %s %u null args\n",
                    timestamp, mesh_tag, mesh_file, 405u);
            }
        }
        return 0x4008u;
    }

    if ((params[8] & 2u) != 0) {
        union {
            uint32_t align;
            unsigned char bytes[48];
        } marker;
        void *(*volatile clear)(void *, int, size_t) = memset;

        osi = g_osi_funcs_p;
        void *cleared = clear(marker.bytes, 0, sizeof marker.bytes);
        marker.bytes[40] = 16;
        ctx = cleared;
        ((mesh_queue_op_t)osi[MESH_OSI_QUEUE_SEND])(queue, &ctx, 0);

        osi = g_osi_funcs_p;
        ((mesh_event_wait_t)osi[MESH_OSI_EVENT_WAIT])(
            (void *)(uintptr_t)g_mesh_stop_event_group,
            to_ds ? 32u : 16u, 0, 1, UINT32_MAX);

        osi = g_osi_funcs_p;
        if (osi != NULL && (log = (mesh_log_t)osi[MESH_OSI_LOG]) != NULL) {
            uint32_t timestamp =
                ((mesh_log_timestamp_t)osi[MESH_OSI_LOG_TIMESTAMP])();
            log(2, mesh_tag, "W (%d) %s: [%s,%d] <done>%s\n",
                timestamp, mesh_tag, mesh_file, 415,
                to_ds ? "MESH_STOP_EVENT_BIT_TODS" : "MESH_STOP_EVENT_BIT_SELF");
        }
    }

    recv_name = to_ds ? "recv toDS" : "recv";
    for (;;) {
        osi = g_osi_funcs_p;
        ctx = NULL;
        if (((mesh_queue_op_t)osi[MESH_OSI_QUEUE_RECV])(queue, &ctx, 0) != 1)
            return 0;

        osi = g_osi_funcs_p;
        if (ctx != NULL &&
            (mesh_load_le32((const unsigned char *)ctx + 40) & 16u) == 0) {
            if (osi != NULL && (log = (mesh_log_t)osi[MESH_OSI_LOG]) != NULL) {
                uint32_t timestamp =
                    ((mesh_log_timestamp_t)osi[MESH_OSI_LOG_TIMESTAMP])();
                const unsigned char *p = ctx;
                int len = (int)((unsigned)p[4] | ((unsigned)p[5] << 8));
                log(2, mesh_tag, "W (%d) %s: [%s,%d] free ctx, len:%d\n",
                    timestamp, mesh_tag, mesh_file, 421, len);
            }
            esp_mesh_free_context(ctx, __func__, 422);
        } else if (osi != NULL &&
                   (log = (mesh_log_t)osi[MESH_OSI_LOG]) != NULL) {
            uint32_t timestamp =
                ((mesh_log_timestamp_t)osi[MESH_OSI_LOG_TIMESTAMP])();
            log(2, mesh_tag, "W (%d) %s: [%s,%d] %s stop\n",
                timestamp, mesh_tag, mesh_file, 424, recv_name);
        }
    }
}
