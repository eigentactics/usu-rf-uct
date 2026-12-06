/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_tcpip_mbox[12];
extern uint32_t s_extra_toDS_qsize;
extern void **g_osi_funcs_p;

extern void esp_mesh_txupQ_pending(void *context, uint32_t arg,
                                   uint32_t value, const char *caller,
                                   uint32_t line);
extern void esp_mesh_discard_context(void *context, uint32_t reason,
                                     const char *caller, uint32_t line);

typedef uint32_t (*queue_count_fn)(void *queue);
typedef int32_t (*queue_receive_fn)(void *queue, void *out, uint32_t ticks);

static void *load_pointer(const void *address)
{
    void *value;
    memcpy(&value, address, sizeof value);
    return value;
}

static uint32_t load_u32(const void *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

uint32_t esp_mesh_flush_tcpip_queue(void)
{
    void *context = NULL;

    if (load_pointer(mesh_tcpip_mbox) == NULL)
        return 0;

    for (;;) {
        queue_count_fn count = (queue_count_fn)g_osi_funcs_p[30];
        if (count(load_pointer(mesh_tcpip_mbox)) == 0)
            return 0;

        queue_receive_fn receive = (queue_receive_fn)g_osi_funcs_p[29];
        void *queue = load_pointer(mesh_tcpip_mbox);
        context = NULL;
        if (receive(queue, &context, 0) != 1)
            continue;

        if (context != NULL) {
            const uint8_t *data = load_pointer(context);
            if (data != NULL) {
                if ((load_u32((const uint8_t *)context + 40) & 4u) != 0) {
                    --s_extra_toDS_qsize;
                } else {
                    esp_mesh_txupQ_pending(context, 0, load_u32(data + 38),
                                           __func__, 0x820u);
                }
            }
        }

        esp_mesh_discard_context(context, 0x4015u, __func__, 0x833u);
    }
}
