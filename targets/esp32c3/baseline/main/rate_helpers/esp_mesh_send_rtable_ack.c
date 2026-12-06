/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_multi_send_ack[14];

extern void esp_mesh_pack_multi_routing_table(uint32_t, uint8_t *, uint8_t *);
extern uint32_t esp_mesh_send_mgmt(const uint8_t *, uint32_t, uint8_t *,
                                  int32_t, uint32_t);
extern uint32_t esp_mesh_push_to_nwk_queue(void *, uint32_t);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char log_tag[] = "mesh";
static const char log_file[] = "mesh_route.c";
static const char null_args_fmt[] = "I (%d) %s: %s %u null args\n";
static const char parent_change_fmt[] =
    "I (%d) %s: <routing table>sending ack, parent changes from "
    "%02x:%02x:%02x:%02x:%02x:%02x to %02x:%02x:%02x:%02x:%02x:%02x\n";
static const char queue_error_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";

static void clear_multi_send_ack(void)
{
    mesh_multi_send_ack[0] = mesh_multi_send_ack[1] = 0;
    mesh_multi_send_ack[2] = mesh_multi_send_ack[3] = 0;
    mesh_multi_send_ack[4] = mesh_multi_send_ack[5] = 0;
    mesh_multi_send_ack[6] = mesh_multi_send_ack[7] = 0;
    mesh_multi_send_ack[8] = mesh_multi_send_ack[9] = 0;
    mesh_multi_send_ack[10] = mesh_multi_send_ack[11] = 0;
    mesh_multi_send_ack[12] = mesh_multi_send_ack[13] = 0;
}

uint32_t esp_mesh_send_rtable_ack(uint32_t force, uint32_t parent_addr)
{
    enum { LOG_SLOT = 332 / 4, TIMESTAMP_SLOT = 340 / 4 };
    const uint8_t *parent = (const uint8_t *)(uintptr_t)parent_addr;
    _Alignas(4) uint8_t option[7] = {5};
    uint32_t result = 0;

    if (parent_addr == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[LOG_SLOT] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[LOG_SLOT];
                uint32_t now = ((mesh_timestamp_fn)osi[TIMESTAMP_SLOT])();
                log(3, log_tag, null_args_fmt, now, log_tag, log_file, 1842u);
            }
        }
        return UINT32_C(0x4008);
    }

    if (force != 0 || memcmp(mesh_multi_send_ack, parent, 6) != 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[LOG_SLOT] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[LOG_SLOT];
                uint32_t now = ((mesh_timestamp_fn)osi[TIMESTAMP_SLOT])();
                log(3, log_tag, parent_change_fmt, now, log_tag,
                    (unsigned)mesh_multi_send_ack[0],
                    (unsigned)mesh_multi_send_ack[1],
                    (unsigned)mesh_multi_send_ack[2],
                    (unsigned)mesh_multi_send_ack[3],
                    (unsigned)mesh_multi_send_ack[4],
                    (unsigned)mesh_multi_send_ack[5],
                    (unsigned)parent[0], (unsigned)parent[1],
                    (unsigned)parent[2], (unsigned)parent[3],
                    (unsigned)parent[4], (unsigned)parent[5]);
            }
        }
        clear_multi_send_ack();
        memcpy(mesh_multi_send_ack, parent, 6);
    }

    esp_mesh_pack_multi_routing_table(10, option, mesh_multi_send_ack);

    if ((option[3] | option[4] | option[5] | option[6]) != 0)
        result = esp_mesh_send_mgmt(parent, 2, option, -1, 0);

    unsigned count = mesh_multi_send_ack[6] & 0x7fu;
    if (count == 0 || count == 0x7fu) {
        clear_multi_send_ack();
    } else {
        struct {
            uint32_t event;
            uint8_t payload[180];
        } message;

        memset(message.payload, 0, sizeof message.payload);
        message.event = 19;
        message.payload[0] = 1;
        memcpy(message.payload + 6, parent, 6);

        if (esp_mesh_push_to_nwk_queue(&message, 0) != 0) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL && osi[LOG_SLOT] != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[LOG_SLOT];
                uint32_t now = ((mesh_timestamp_fn)osi[TIMESTAMP_SLOT])();
                /* The original call sets no arguments after the line number. */
                log(1, log_tag, queue_error_fmt, now, log_tag, log_file, 1880u);
            }
        }
    }

    return result;
}
