/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_is_mesh_started;
extern uint32_t g_log_level;
extern uint32_t g_mesh_is_root;
extern uint8_t MESH_ZERO_ADDR[6];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t esp_mesh_push_to_tcpip_queue(void **, uint32_t);
extern uint32_t esp_mesh_send_block_start(uint32_t, void *, void *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);
typedef uint32_t (*mesh_timeout_fn)(uint32_t);

enum {
    OSI_TIMEOUT = 160 / 4,
    OSI_LOG = 332 / 4,
    OSI_TIMESTAMP = 340 / 4,
    MESH_NOT_STARTED = 0x4004,
    MESH_INVALID_ARGUMENT = 0x4008,
    MESH_QUEUE_FULL = 0x400d
};

static const char mesh_log_source[] = "mesh_main.c\0mesh";
#define MESH_LOG_TAG (mesh_log_source + sizeof("mesh_main.c"))

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void log_null_argument(unsigned line)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[OSI_LOG] != NULL) {
        mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG];
        uint32_t timestamp = ((mesh_timestamp_fn)osi[OSI_TIMESTAMP])();
        log(3, MESH_LOG_TAG, "I (%d) %s: %s %u null args\n",
            (int)timestamp, MESH_LOG_TAG, mesh_log_source, line);
    }
}

uint32_t esp_mesh_delivery_toDS(void *ctx, void *unused1,
                               uint32_t unused2, uint32_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;

    void *queued_ctx = ctx;

    if (g_is_mesh_started == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[OSI_LOG] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG];
                uint32_t timestamp = ((mesh_timestamp_fn)osi[OSI_TIMESTAMP])();
                log(3, MESH_LOG_TAG, "I (%d) %s: mesh is not started\n",
                    (int)timestamp, MESH_LOG_TAG);
            }
        }
        return MESH_NOT_STARTED;
    }

    if (ctx == NULL) {
        log_null_argument(1105);
        return MESH_INVALID_ARGUMENT;
    }

    const unsigned char *context = ctx;
    const unsigned char *buf =
        (const unsigned char *)(uintptr_t)load_le32(context);
    if (buf == NULL) {
        log_null_argument(1106);
        return MESH_INVALID_ARGUMENT;
    }

    if ((load_le32(context + 40) & 1u) != 0 &&
        (load_le32(buf + 18) & UINT32_C(0x0100c000)) ==
            UINT32_C(0x01000000)) {
        const unsigned char *addr = buf + 22;
        if (esp_mesh_match_self(addr) == 0) {
            int (*volatile compare)(const void *, const void *, size_t) =
                memcmp;
            if (compare(addr, MESH_ZERO_ADDR, 6) == 0)
                (void)*(const volatile unsigned char *)&g_mesh_is_root;
        }
    }

    context = queued_ctx;
    int may_block = (load_le32(context + 40) & 3u) == 1u;
    void **osi = g_osi_funcs_p;
    uint32_t timeout =
        ((mesh_timeout_fn)osi[OSI_TIMEOUT])(load_le32(context + 36));
    uint32_t result = esp_mesh_push_to_tcpip_queue(&queued_ctx, timeout);

    if (!may_block || result != MESH_QUEUE_FULL)
        return result;

    osi = g_osi_funcs_p;
    if (osi != NULL && osi[OSI_LOG] != NULL) {
        mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG];
        uint32_t timestamp = ((mesh_timestamp_fn)osi[OSI_TIMESTAMP])();
        const unsigned char *current = queued_ctx;
        void *current_buf = (void *)(uintptr_t)load_le32(current);
        int len = (int)current[4] | ((int)current[5] << 8);
        log(2, MESH_LOG_TAG,
            "W (%d) %s: [%s,%d] tid:MESH_TX_TO_DS, ctx:%p, len:%d, buf:%p\n",
            (int)timestamp, MESH_LOG_TAG, mesh_log_source, 1118,
            queued_ctx, len, current_buf);
    }

    if (esp_mesh_send_block_start(4, NULL, queued_ctx, MESH_QUEUE_FULL) == 0)
        return result;

    osi = g_osi_funcs_p;
    if (osi != NULL && osi[OSI_LOG] != NULL) {
        mesh_log_fn log = (mesh_log_fn)osi[OSI_LOG];
        uint32_t timestamp = ((mesh_timestamp_fn)osi[OSI_TIMESTAMP])();
        log(1, MESH_LOG_TAG, "E (%d) %s: [%s,%d] block start fail\n",
            (int)timestamp, MESH_LOG_TAG, mesh_log_source, 1121);
    }

    return UINT32_MAX;
}
