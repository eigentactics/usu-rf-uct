/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stdbool.h>

extern bool esp_mesh_get_self_organized(void);
extern int32_t esp_wifi_set_mode(int32_t mode);

extern uint8_t s_mesh_running_channel;
extern uint8_t g_is_standalone_sta;
extern uint8_t g_mesh_manual_nwk[8];

typedef uint32_t mesh_word_t __attribute__((__may_alias__));
typedef uint16_t mesh_half_t __attribute__((__may_alias__));

uint32_t mesh_process_parent_organized(void *arg, void *unused,
                                       uint32_t unused2, uint32_t unused3)
{
    uint8_t *msg = arg;

    (void)unused;
    (void)unused2;
    (void)unused3;

    if (esp_mesh_get_self_organized()) {
        uint8_t channel = msg[5];

        *(volatile mesh_word_t *)(msg + 0) = 6;
        s_mesh_running_channel = channel;

        if (msg[4] != 0) {
            *(volatile mesh_word_t *)(msg + 0) = 43;
            if (g_is_standalone_sta == 0)
                (void)esp_wifi_set_mode(1);
        }
    } else {
        mesh_half_t value = *(const mesh_half_t *)(g_mesh_manual_nwk + 4);

        if (value != 0) {
            mesh_word_t word = *(const mesh_word_t *)(g_mesh_manual_nwk + 0);

            *(volatile mesh_word_t *)(msg + 0) = 36;
            *(volatile mesh_word_t *)(msg + 4) = word;
            *(volatile mesh_half_t *)(msg + 8) = value;
            *(volatile uint8_t *)(msg + 10) = 1;
        }
    }

    return 0;
}
