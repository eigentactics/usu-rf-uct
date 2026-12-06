/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern int wifi_init_completed(void);
extern int esp_wifi_ftm_end_session_local(void);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_ftm_end_session(void)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    struct {
        void *fn;
        void *arg;
        uint32_t arg_size;
    } cfg = {
        (void *)esp_wifi_ftm_end_session_local,
        (void *)0,
        0
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
