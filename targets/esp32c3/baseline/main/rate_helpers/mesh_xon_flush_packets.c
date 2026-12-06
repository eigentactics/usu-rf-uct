/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern void esp_mesh_discard_context(void *, uint32_t, const char *, uint32_t);
extern void esp_mesh_txupQ_pending(void *, uint32_t, uint32_t,
                                  const char *, uint32_t);
extern uint32_t mesh_xon_deliver_packet(void *);

typedef uint32_t (*queue_count_fn)(void *);
typedef uint32_t (*queue_receive_fn)(void *, void **, uint32_t);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*log_timestamp_fn)(void);

enum {
    QUEUE_RECEIVE = 116 / 4,
    QUEUE_COUNT = 120 / 4,
    LOG_WRITE = 332 / 4,
    LOG_TIMESTAMP = 340 / 4
};

static const char function_name[] = "mesh_xon_flush_packets";
static const char log_tag[] = "mesh";
static const char source_file[] = "mesh_schedule.c";

static uint32_t load_le16(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const void *address)
{
    const unsigned char *p = address;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void *load_pointer(const void *address)
{
    return (void *)(uintptr_t)load_le32(address);
}

static void log_pandora(void)
{
    void **osi = g_osi_funcs_p;
    log_fn log = osi ? (log_fn)osi[LOG_WRITE] : (log_fn)0;

    if (log) {
        uint32_t timestamp = ((log_timestamp_fn)osi[LOG_TIMESTAMP])();
        log(1, log_tag, "E (%d) %s: [%s,%d] pandora\n\n",
            timestamp, log_tag, source_file, 2598);
    }
}

uint32_t mesh_xon_flush_packets(void *arg0, void *arg1,
                                uint32_t arg2, uint32_t arg3)
{
    void *ctx = 0;

    (void)arg0;
    (void)arg1;
    (void)arg2;
    (void)arg3;

    for (;;) {
        void **osi;
        log_fn log;
        uint32_t timestamp;
        const unsigned char *buf;
        uint32_t address;

        osi = g_osi_funcs_p;
        if (((queue_count_fn)osi[QUEUE_COUNT])(load_pointer(mesh_tx_mbox)) == 0)
            return 0;

        osi = g_osi_funcs_p;
        ctx = 0;
        if (((queue_receive_fn)osi[QUEUE_RECEIVE])(
                load_pointer(mesh_tx_mbox), &ctx, UINT32_MAX) != 1)
            continue;

        if (!ctx) {
            osi = g_osi_funcs_p;
            log = osi ? (log_fn)osi[LOG_WRITE] : (log_fn)0;
            if (log) {
                timestamp = ((log_timestamp_fn)osi[LOG_TIMESTAMP])();
                log(1, log_tag, "E (%d) %s: [%s,%d] ctx NULL\n",
                    timestamp, log_tag, source_file, 2598);
            }
            goto recheck_context;
        }

        if (!load_pointer(ctx)) {
            osi = g_osi_funcs_p;
            log = osi ? (log_fn)osi[LOG_WRITE] : (log_fn)0;
            if (!log)
                goto missing_buffer;

            timestamp = ((log_timestamp_fn)osi[LOG_TIMESTAMP])();
            log(1, log_tag,
                "E (%d) %s: [%s,%d] ctx:%p<%s>, ctx->buf NULL\n",
                timestamp, log_tag, source_file, 2598, ctx,
                (load_le32((const unsigned char *)ctx + 40) & 16u)
                    ? "stop" : "");

        recheck_context:
            if (!ctx)
                log_pandora();
            if (load_pointer(ctx))
                goto discard_invalid;

        missing_buffer:
            log_pandora();
            goto discard_invalid;
        }

        if (load_le16((const unsigned char *)ctx + 4) <
            (g_mesh_topology ? 47u : 42u)) {
            osi = g_osi_funcs_p;
            log = osi ? (log_fn)osi[LOG_WRITE] : (log_fn)0;
            if (log) {
                timestamp = ((log_timestamp_fn)osi[LOG_TIMESTAMP])();
                log(1, log_tag, "E (%d) %s: [%s,%d] invalid ctx->len:%d\n",
                    timestamp, log_tag, source_file, 2598,
                    (int)load_le16((const unsigned char *)ctx + 4));
                if (!ctx)
                    log_pandora();
            }

        discard_invalid:
            esp_mesh_discard_context(ctx, 8, function_name, 2598);
        }

        buf = load_pointer(ctx);
        if ((load_le32(buf + 18) & UINT32_C(0x0100c000)) ==
            UINT32_C(0x01000000)) {
            address = load_le32(buf + 38);
            if (address != 0 && address != UINT32_C(0x0fffffff))
                esp_mesh_txupQ_pending(ctx, 0, address, function_name, 2603);
        }

        if (*(const unsigned char *)&g_mesh_is_root == 0) {
            esp_mesh_discard_context(ctx, 6, function_name, 2617);
        } else if (load_le32(buf + 18) & UINT32_C(0x04000000)) {
            esp_mesh_discard_context(ctx, 6, function_name, 2608);
        } else if (mesh_xon_deliver_packet(ctx) != 0) {
            esp_mesh_discard_context(ctx, 6, function_name, 2613);
        }
    }
}
