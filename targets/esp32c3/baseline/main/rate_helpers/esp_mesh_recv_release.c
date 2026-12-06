/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

_Alignas(4) extern uint8_t mesh_tcpip_mbox[12];
extern void **g_osi_funcs_p;
extern void esp_mesh_flush_tcpip_queue(uint32_t);

uint32_t esp_mesh_recv_release(uint32_t release)
{
    uint32_t item = 0;

    if (release != 0) {
        void *queue;

        esp_mesh_flush_tcpip_queue(release);
        memcpy(&queue, mesh_tcpip_mbox, sizeof queue);

        if (queue != 0) {
            typedef int32_t (*queue_receive_fn)(void *, void *, uint32_t);
            queue_receive_fn receive = (queue_receive_fn)g_osi_funcs_p[27];
            (void)receive(queue, &item, 0);
        }
    }

    return 0;
}
