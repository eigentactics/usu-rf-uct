/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int esp_wifi_internal_reg_netstack_buf_cb_local(void *);
extern int esp_wifi_ipc_internal(void *, int);

int esp_wifi_internal_reg_netstack_buf_cb(void *cb1, void *cb2)
{
    void *args[2] = { cb1, cb2 };
    struct {
        void *fn;
        void *arg;
        uint32_t arg_size;
    } cfg = {
        (void *)esp_wifi_internal_reg_netstack_buf_cb_local,
        args,
        0
    };

    return esp_wifi_ipc_internal(&cfg, 1);
}
