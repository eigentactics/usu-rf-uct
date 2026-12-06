/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_tx_mbox[168];
extern uint8_t mesh_tx_task[48];
extern void **g_osi_funcs_p;

typedef uint32_t queue_word_t __attribute__((__may_alias__));
typedef int32_t (*queue_send_fn)(void *, void *, uint32_t);

uint32_t esp_mesh_push_to_ps_tx_queue(uint32_t event)
{
    if (event == 12u || event == 15u) {
        uint32_t queue = *(const volatile queue_word_t *)(mesh_tx_mbox + 0x90);

        if (queue != 0u && ((const volatile uint8_t *)mesh_tx_task)[0x14] != 0u) {
            queue_send_fn send = (queue_send_fn)g_osi_funcs_p[27];
            (void)send((void *)(uintptr_t)queue, &event, UINT32_MAX);
        }
    }

    if ((event & ~UINT32_C(2)) == 13u) {
        uint32_t queue = *(const volatile queue_word_t *)(mesh_tx_mbox + 0x9c);

        if (queue != 0u && ((const volatile uint8_t *)mesh_tx_task)[0x2c] != 0u) {
            queue_send_fn send = (queue_send_fn)g_osi_funcs_p[27];
            (void)send((void *)(uintptr_t)queue, &event, UINT32_MAX);
        }
    }

    return 0u;
}
