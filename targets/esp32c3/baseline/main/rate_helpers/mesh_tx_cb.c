/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_tx_task[48];
extern uint32_t g_mesh_topology;
extern uint16_t g_mesh_max_layer;

extern void mesh_mutex_lock(void *, const char *, uint32_t);
extern uint32_t mesh_mutex_unlock(void *, const char *, uint32_t);
extern uint32_t esp_mesh_match_self(const void *);
extern uint32_t mesh_topo_get_ttl(const void *, const void *);
extern void esp_mesh_push_to_nwk_queue(void *, uint32_t);
extern void esp_mesh_push_to_ack_state_queue(void *, uint32_t);

static const char mesh_tx_cb_name[] = "mesh_tx_cb";

static inline uint32_t load_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static inline uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t mesh_tx_cb(void *arg0, void *arg1, uint32_t arg2, uint32_t arg3)
{
    const unsigned char *tx = arg0;
    uint32_t message[46];

    (void)arg1;
    (void)arg2;
    (void)arg3;

    mesh_mutex_lock((void *)(uintptr_t)load_le32(mesh_tx_task + 4),
                    mesh_tx_cb_name, 782);

    if (tx != NULL) {
        const unsigned char *buffer =
            (const unsigned char *)(uintptr_t)load_le32(tx + 4);
        uintptr_t frame_addr = (uintptr_t)load_le32(buffer + 4);
        frame_addr += load_le16(tx + 20) + (uint32_t)tx[32] + 8u;
        const unsigned char *frame = (const unsigned char *)frame_addr;
        uint32_t option_offset = g_mesh_topology != 0 ? 33u : 28u;
        uint32_t flags = load_le32(frame + 4);
        unsigned char *message_bytes = (unsigned char *)message;

        if ((((flags & UINT32_C(0x01000000)) != 0 &&
              (uint32_t)frame[1] * 4u - option_offset > 3u) ||
             ((flags & UINT32_C(0x00800000)) != 0 &&
              (uint32_t)frame[1] * 4u - option_offset > 2u)) &&
            frame[option_offset] == 4u &&
            esp_mesh_match_self(frame + 14) != 0) {
            uint32_t ttl = mesh_topo_get_ttl(frame, frame + 28);
            if (ttl == (uint32_t)g_mesh_max_layer * 2u - 1u) {
                memset(message_bytes + 4, 0, 180);
                message[0] = 37;
                const unsigned char *link =
                    (const unsigned char *)(uintptr_t)load_le32(tx + 44);
                message_bytes[4] = link[19];
                message[2] = load_le32(frame + 20);
                esp_mesh_push_to_nwk_queue(message, 0);
                goto unlock;
            }
        }

        message[0] = load_le32(frame + 20);
        const unsigned char *link =
            (const unsigned char *)(uintptr_t)load_le32(tx + 44);
        message[1] = link[19];
        esp_mesh_push_to_ack_state_queue(message, 0);
    }

unlock:
    return mesh_mutex_unlock((void *)(uintptr_t)load_le32(mesh_tx_task + 4),
                             mesh_tx_cb_name, 837);
}
