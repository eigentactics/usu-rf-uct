/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"
#include "net80211/regdomain.h"

extern int wifi_get_country(void *);

int esp_wifi_get_country_code(char *code)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (code == NULL)
        return ESP_ERR_INVALID_ARG;

    /* The retail frame reserves 16 bytes for the 12-byte wifi_country_t. */
    _Alignas(4) uint8_t country[16] = {0};
    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    int result = ESP_ERR_NO_MEM;

    if (req != NULL) {
        req->cmd = WIFI_IOCTL_GET_COUNTRY;
        req->arg2.ptr = country;
        req->handler = wifi_get_country;
        req->arg.u16 = 0;
        req->arg.bytes[2] = 0;
        req->arg3.u32 = 0;
        result = ieee80211_ioctl(req);
    }

    /* Copies the code even when the request failed, as retail does. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(code, country, sizeof ((struct wifi_country *)0)->cc);
    return result;
}
