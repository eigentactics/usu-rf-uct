/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern int wifi_init_completed(void);
extern int wifi_on_coex_schm_phase_process(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_internal_on_coex_schm_phase(void)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg = { wifi_on_coex_schm_phase_process, NULL, 0 };

    (void)esp_wifi_ipc_internal(&cfg, 0);
    return 0;
}
