/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern int wifi_init_completed(void);
extern int esp_wifi_ftm_resp_set_offset_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_ftm_resp_set_offset(int16_t offset)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = {
        esp_wifi_ftm_resp_set_offset_local,
        &offset,
        0
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
