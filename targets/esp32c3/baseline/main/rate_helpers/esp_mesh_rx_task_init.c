/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t mesh_rx_mbox[12];
extern void *mesh_rx_task;
extern void **g_osi_funcs_p;

extern void esp_mesh_wifi_recv_cb(void);
extern int32_t esp_wifi_mesh_reg_rxcb(void (*callback)(void));
extern int32_t esp_mesh_create_mbox(void *mbox, uint32_t count,
                                    uint32_t item_size);
extern void mesh_rx_task_main(void *arg);
extern void mesh_rx_task_deinit(void);

typedef uint32_t mbox_word_t __attribute__((__may_alias__));

typedef int32_t (*task_create_fn)(void (*entry)(void *), const char *name,
                                  uint32_t stack_size, void *arg,
                                  uint32_t priority, void **handle);

uint32_t esp_mesh_rx_task_init(void)
{
    if (*(const mbox_word_t *)(const void *)mesh_rx_mbox != 0)
        return 0;

    (void)esp_wifi_mesh_reg_rxcb(esp_mesh_wifi_recv_cb);

    if (esp_mesh_create_mbox(mesh_rx_mbox, 64, 4) != 0)
        return UINT32_C(0x4007);

    if (mesh_rx_task != 0)
        return 0;

    task_create_fn create = (task_create_fn)g_osi_funcs_p[148 / 4];
    (void)create(mesh_rx_task_main, "MRX", 3072, 0, 13, &mesh_rx_task);

    if (mesh_rx_task != 0)
        return 0;

    mesh_rx_task_deinit();
    return UINT32_MAX;
}
