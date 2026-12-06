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

extern int ieee80211_regdomain_get_country_info(const char *, void *, uint8_t *);
extern int wifi_set_country(void *);

/*
 * Request: arg2 points at the country built on this stack; the call waits
 * for the handler, so the pointer stays valid.
 */
int esp_wifi_set_country_code(const char *code, uint8_t automatic)
{
    struct wifi_country country = {0};
    uint8_t last_channel;

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    if (ieee80211_regdomain_get_country_info(code, &country, &last_channel) < 0)
        return ESP_ERR_INVALID_ARG;

    memcpy(country.cc, code, sizeof country.cc);
    country.nchan = (uint8_t)(last_channel + 1 - country.schan);
    country.policy = (uint32_t)(automatic ^ 1u);   /* AUTO = 0, MANUAL = 1 */

    struct wifi_ioctl_req *req = g_osi_funcs_p->_wifi_zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_COUNTRY;
    req->handler = wifi_set_country;
    req->arg.u16 = 0;
    req->arg.bytes[2] = 0;
    req->arg2.ptr = &country;
    req->arg3.u32 = 0;

    return ieee80211_ioctl(req);
}
