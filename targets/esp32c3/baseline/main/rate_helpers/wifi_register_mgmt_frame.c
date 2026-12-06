/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"

/* arg2 and arg3 hold esp_wifi_register_mgmt_frame_internal(type, subtype). */
int wifi_register_mgmt_frame(void *arg)
{
    const struct wifi_ioctl_req *req = arg;
    uint32_t subtype_mask;
    uint32_t type_mask;
    memcpy(&subtype_mask, &req->arg3, sizeof subtype_mask);
    memcpy(&type_mask, &req->arg2, sizeof type_mask);
    g_ic.mgmt_frame_type_mask = type_mask;
    g_ic.mgmt_frame_subtype_mask = subtype_mask;
    return 0;
}
