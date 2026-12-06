/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_is_wifi_connected;
extern uint8_t g_mesh_ext_cfg[208];
extern uint32_t g_mesh_stop_reconnection;
extern uint32_t g_mesh_is_root;
extern uint8_t mesh_tx_task[48];
extern uint8_t MESH_ZERO_ADDR[6];

extern int esp_mesh_match_self(const void *);
extern void esp_mesh_discard_context(void *, int, const char *, unsigned);
extern int mesh_xon_deliver_packet(void *);
extern void mesh_xon_flush_packets(void);
extern void esp_mesh_tx_tid_flush(void);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef unsigned (*mesh_timestamp_fn)(void);
typedef uint32_t (*mesh_ms_to_ticks_fn)(uint32_t);
typedef int (*mesh_queue_receive_fn)(void *, void *, uint32_t);

static const char log_tag[] = "mesh";
static const char source_file[] = "mesh_schedule.c";
static const char function_name[] = "mesh_xon_process_disconnected";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static int is_root(void)
{
    return *(const unsigned char *)&g_mesh_is_root != 0;
}

static uint32_t null_argument(unsigned line)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            unsigned now = ((mesh_timestamp_fn)osi[85])();
            log(3, log_tag, "I (%d) %s: %s %u null args\n",
                now, log_tag, source_file, line);
        }
    }
    return 0x4008u;
}

static void log_stopped_drop(void)
{
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            unsigned now = ((mesh_timestamp_fn)osi[85])();
            log(3, log_tag, "I (%d) %s: <stop>drop packet\n",
                now, log_tag);
        }
    }
}

uint32_t mesh_xon_process_disconnected(void *queue, void *context,
                                       uint32_t result_addr, uint32_t unused)
{
    const uint8_t *ctx = context;
    const uint8_t *packet;
    uint32_t *handled;
    uint32_t packet_addr;
    int discard_reason;

    (void)unused;

    if (queue == 0)
        return null_argument(0xa43u);
    if (context == 0)
        return null_argument(0xa44u);

    packet_addr = load_le32(ctx);
    if (packet_addr == 0)
        return null_argument(0xa45u);
    if (result_addr == 0)
        return null_argument(0xa46u);

    packet = (const uint8_t *)(uintptr_t)packet_addr;
    handled = (uint32_t *)(uintptr_t)result_addr;
    *handled = 0;

    for (;;) {
        if (g_is_wifi_connected != 0 ||
            (g_mesh_ext_cfg[196] & 2u) != 0 ||
            g_mesh_stop_reconnection != 0) {
            if (!is_root())
                return 0;

            if ((load_le32(packet + 18) & 0x04000000u) != 0)
                esp_mesh_discard_context(context, 6, function_name, 0xa72u);
            else if (mesh_xon_deliver_packet(context) != 0)
                esp_mesh_discard_context(context, 6, function_name, 0xa76u);

            mesh_xon_flush_packets();
            esp_mesh_tx_tid_flush();
            *handled = 1;
            return 0;
        }

        if (mesh_tx_task[36] == 0) {
            discard_reason = 6;
            log_stopped_drop();
            break;
        }

        if ((load_le32(ctx + 40) & 1u) != 0 &&
            (load_le32(packet + 18) & 0x0100c000u) == 0x01000000u &&
            esp_mesh_match_self(packet + 22) == 0) {
            int zero_addr = memcmp(packet + 22, MESH_ZERO_ADDR, 6) == 0;
            uint32_t flags = load_le32(ctx + 40);

            if (!(zero_addr && is_root() && (flags & 4u) == 0) &&
                !((flags & 8u) != 0 && (packet[14] & 32u) != 0)) {
                discard_reason = 7;
                if (mesh_tx_task[36] == 0) {
                    discard_reason = 6;
                    log_stopped_drop();
                }
                break;
            }
        }

        {
            uint32_t message = 14;
            void **osi = g_osi_funcs_p;
            mesh_queue_receive_fn receive = (mesh_queue_receive_fn)osi[29];
            uint32_t ticks = ((mesh_ms_to_ticks_fn)osi[40])(10);

            if (receive(queue, &message, ticks) == 1 && message == 16) {
                osi = g_osi_funcs_p;
                if (osi != 0 && osi[83] != 0) {
                    mesh_log_fn log = (mesh_log_fn)osi[83];
                    unsigned now = ((mesh_timestamp_fn)osi[85])();
                    const char *role = is_root() ? "root" : "non-root";
                    log(2, log_tag, "W (%d) %s: [%s,%d] <flush>%s, disconnect\n",
                        now, log_tag, source_file, 0xa63, role);
                }
                mesh_xon_flush_packets();
            }
        }
    }

    esp_mesh_discard_context(context, discard_reason, function_name, 0xa5cu);
    *handled = 1;
    return 0;
}
