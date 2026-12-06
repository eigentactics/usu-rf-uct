/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_nwk_mbox[12];
extern void *mesh_nwk_task;
extern void **g_osi_funcs_p;
extern uint32_t s_first_short_time_retries;
extern uint8_t s_is_parent_set;
extern uint32_t s_mesh_beacon_interval;

extern uint32_t esp_wifi_scan_get_ap_num(uint16_t *);
extern uint32_t esp_wifi_scan_get_cur_ap_record(void *, void *, void *);
extern void esp_mesh_conn_deinit(void *);

/* Capture the RV32 a0 value left by each possible final call. */
extern uint32_t esp_mesh_free_mbox(void *);
typedef uint32_t (*task_delete_fn)(void *);

typedef uint32_t mailbox_word __attribute__((__may_alias__));

uint32_t mesh_nwk_task_deinit(void)
{
    uint16_t ap_count = 0;
    (void)esp_wifi_scan_get_ap_num(&ap_count);

    while (*(volatile uint16_t *)&ap_count != 0) {
        if (esp_wifi_scan_get_cur_ap_record(NULL, NULL, NULL) != 0)
            break;
    }

    esp_mesh_conn_deinit(g_mesh_conn);

    (void)esp_mesh_free_mbox(mesh_nwk_mbox);
    volatile mailbox_word *mbox = (volatile mailbox_word *)mesh_nwk_mbox;
    mbox[0] = 0;
    mbox[1] = 0;
    mbox[2] = 0;

    /* Retail loads the task handle into a0 (lw a0,0(s0); beqz a0), so with no
     * task it returns that NULL, not esp_mesh_free_mbox's result. */
    void *task = mesh_nwk_task;
    uint32_t result = (uint32_t)(uintptr_t)task;
    if (task != NULL) {
        task_delete_fn delete_task = (task_delete_fn)g_osi_funcs_p[38];
        result = delete_task(task);
        mesh_nwk_task = NULL;
    }

    s_first_short_time_retries = 0;
    s_is_parent_set = 0;
    s_mesh_beacon_interval = 300;
    return result;
}
