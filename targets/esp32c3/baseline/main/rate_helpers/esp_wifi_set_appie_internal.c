/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_appie_process(void *);

/*
 * Request: arg.bytes[0] wifi_appie_t type, [1] the caller's flag byte,
 * arg2 the IE length, arg3 the IE data.
 */
int esp_wifi_set_appie_internal(uint8_t type, uint8_t *data,
                                uint16_t length, uint8_t flags)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;

    /* The retail body copies the _wifi_zalloc pointer one byte at a time. */
    void *(*zalloc)(size_t);
    const unsigned char *slot = (const unsigned char *)g_osi_funcs_p +
                                offsetof(struct wifi_osi_funcs, _wifi_zalloc);
    unsigned char *repr = (unsigned char *)&zalloc;
    for (size_t i = 0; i < sizeof zalloc; ++i)
        repr[i] = slot[i];

    struct wifi_ioctl_req *req = zalloc(sizeof *req);
    if (req == NULL)
        return ESP_ERR_NO_MEM;

    req->cmd = WIFI_IOCTL_SET_APPIE;
    req->arg.bytes[0] = type;
    req->arg.bytes[1] = flags;
    req->arg.bytes[2] = 0;
    req->arg3.ptr = data;
    req->arg2.u32 = length;
    req->handler = wifi_set_appie_process;
    return ieee80211_ioctl(req);
}
