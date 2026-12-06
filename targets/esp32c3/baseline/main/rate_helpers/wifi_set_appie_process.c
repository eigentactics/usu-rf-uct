/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"

extern int ieee80211_set_appie(uint8_t, void *, uint16_t, uint8_t);

/*
 * WIFI_IOCTL_SET_APPIE: ieee80211_set_appie(arg.bytes[0], arg3.ptr,
 * arg2.u16, arg.bytes[1]).
 */
int wifi_set_appie_process(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    uint8_t fourth = req->arg.bytes[1];
    uint16_t third;
    void *second;

    memcpy(&third, &req->arg2, sizeof third);
    memcpy(&second, &req->arg3, sizeof second);

    return ieee80211_set_appie(req->arg.bytes[0], second, third, fourth);
}
