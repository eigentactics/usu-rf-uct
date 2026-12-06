/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_ps_process(void *);

/* wifi_ps_type_t, esp_wifi_types_generic.h: NONE, MIN_MODEM, MAX_MODEM */
#define WIFI_PS_MAX_MODEM 2u

int esp_wifi_set_ps(uint32_t ps)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (ps > WIFI_PS_MAX_MODEM)
        return ESP_ERR_INVALID_ARG;

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);

    /* The retail wrapper ignores both allocation failure and the result. */
    if (req != NULL) {
        req->handler = wifi_set_ps_process;
        req->cmd = WIFI_IOCTL_SET_PS;
        req->arg.u8 = (uint8_t)ps;
        (void)ieee80211_ioctl(req);
    }

    return ESP_OK;
}
