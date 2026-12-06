/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_is_root;
extern uint8_t g_is_wifi_connected;

extern void esp_mesh_remove_children(uint32_t, const uint8_t *, uint32_t);
extern void esp_mesh_send_rmv_announcement(uint32_t, const uint8_t *, uint32_t);

uint32_t mesh_nwk_process_leaf(void);

/*
 * The nominal prototype has no parameters, but the original consumes the
 * incoming a0, a1, and a2 registers. Use a separate C identifier to capture
 * those registers at the same external entry point.
 */
uint32_t mesh_nwk_process_leaf_entry(uint32_t arg0, const uint8_t *arg1,
                                    uint32_t arg2)
    __asm__("mesh_nwk_process_leaf");

uint32_t mesh_nwk_process_leaf_entry(uint32_t arg0, const uint8_t *arg1,
                                    uint32_t arg2)
{
    /* On the pinned little-endian target, the original tests only byte 0. */
    if (*(const unsigned char *)&g_mesh_is_root != 0 ||
        g_is_wifi_connected == 0) {
        arg1 = 0;
    }

    esp_mesh_remove_children(arg0, arg1, arg2);

    if (arg1 != 0 && (arg1[3] | arg1[4] | arg1[5] | arg1[6]) != 0) {
        esp_mesh_send_rmv_announcement(10, arg1, arg2);
    }

    return 0;
}
