/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t send_block_mbox[12];
extern void *send_block_task;
extern void **g_osi_funcs_p;

extern uint32_t esp_mesh_create_mbox(void *mbox, uint32_t count,
                                    uint32_t item_size);
extern void mesh_send_block_main(void *arg);
extern void mesh_send_block_deinit(void);

typedef int32_t (*task_create_fn)(void *entry, const char *name,
                                  uint32_t stack_depth, void *arg,
                                  uint32_t priority, void *handle_out);

uint32_t esp_mesh_send_block_init(void)
{
    uint32_t mbox_handle;
    memcpy(&mbox_handle, send_block_mbox, sizeof mbox_handle);
    if (mbox_handle != 0)
        return 0;

    if (esp_mesh_create_mbox(send_block_mbox, 1, 20) != 0)
        return UINT32_C(0x4007);

    if (send_block_task != 0)
        return 0;

    task_create_fn create_task = (task_create_fn)g_osi_funcs_p[37];
    (void)create_task((void *)mesh_send_block_main, "MTXBLK", 2048,
                      0, 7, &send_block_task);

    if (send_block_task != 0)
        return 0;

    mesh_send_block_deinit();
    return UINT32_MAX;
}
