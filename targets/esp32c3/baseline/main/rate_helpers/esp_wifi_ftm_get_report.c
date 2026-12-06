/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_ic[];
extern int wifi_init_completed(void);
extern int esp_wifi_ftm_get_report_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_ftm_get_report(void *report, uint8_t count)
{
    if (wifi_init_completed() == 0)
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (report == 0)
        return 0x102;

    struct {
        void *report;
        uint8_t count;
    } args;

    struct {
        int (*fn)(void *);
        void *arg;
        uint32_t arg_size;
    } cfg;

    args.report = report;
    args.count = count;
    cfg.fn = esp_wifi_ftm_get_report_local;
    cfg.arg = &args;
    cfg.arg_size = 0;

    return esp_wifi_ipc_internal(&cfg, 1);
}
