/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_send_deauth_local(uint8_t *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_internal_issue_disconnect(uint8_t reason)
{
    struct {
        void *fn;
        void *arg;
        uint32_t arg_size;
    } cfg = {
        .fn = (void *)esp_wifi_send_deauth_local,
        .arg = &reason,
        .arg_size = 0,
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
