/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_init_ps_type;
extern uint8_t g_is_wifi_connected;
extern uint8_t mesh_tx_mbox[168];
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_forward_check_active(uint32_t, uint8_t *, uint8_t *);

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef int32_t (*mesh_queue_fn)(void *, void *, uint32_t);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static void mesh_ps_tx_log_failure(int line)
{
    static const char tag[] = "mesh";
    static const char format[] = "E (%d) %s: [%s,%d] pandora\n\n";
    static const char file[] = "mesh_schedule.c";

    void **osi = g_osi_funcs_p;
    if (osi != 0) {
        mesh_log_fn log_write = (mesh_log_fn)osi[332 / 4];
        if (log_write != 0) {
            uint32_t timestamp = ((mesh_timestamp_fn)osi[340 / 4])();
            log_write(1, tag, format, (int32_t)timestamp, tag, file, line);
        }
    }
}

uint32_t mesh_ps_tx(uint32_t selector, uint32_t queue_index,
                    uint32_t packet, uint32_t current, uint32_t limit,
                    uint32_t result_addr)
{
    if (g_mesh_init_ps_type == 0 ||
        (queue_index == 6 && g_is_wifi_connected == 0))
        return UINT32_MAX;

    uint8_t check[2] = {1, 0};
    if (esp_mesh_forward_check_active(packet, &check[0], &check[1]) != 0 ||
        check[1] == 0)
        return UINT32_MAX;

    uint32_t notification_offset = selector == 0 ? 120u : 132u;
    uint32_t notification_queue =
        *(const mesh_word_t *)(mesh_tx_mbox + notification_offset);

    mesh_queue_fn receive = (mesh_queue_fn)g_osi_funcs_p[112 / 4];
    uint32_t queue_handle =
        *(const mesh_word_t *)((uintptr_t)mesh_tx_mbox + 12u * queue_index);
    if (receive((void *)(uintptr_t)queue_handle, &packet, UINT32_MAX) != 1)
        mesh_ps_tx_log_failure(2041);

    uint8_t *result = (uint8_t *)(uintptr_t)result_addr;
    if (check[0] != 0 && (int32_t)current < (int32_t)limit) {
        mesh_word_t *flags = (mesh_word_t *)((uintptr_t)packet + 40u);
        uint32_t old_flags = *flags;
        if ((old_flags & 0x4000u) == 0) {
            *flags = old_flags | 0x4000u;
            mesh_queue_fn send = (mesh_queue_fn)g_osi_funcs_p[108 / 4];
            if (send((void *)(uintptr_t)notification_queue,
                     &queue_index, UINT32_MAX) != 1)
                mesh_ps_tx_log_failure(2062);
        }
        *result = 0;
    } else {
        *result = 1;
    }

    return 0;
}
