/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ioctl.h"

extern int ic_csi_set_config(void *);

int wifi_csi_set_config(void *arg)
{
    struct wifi_ioctl_req *req = arg;

    /* esp_wifi_set_csi_config() copies its wifi_csi_config_t into the request at +20. */
    return ic_csi_set_config(&req->arg3);
}
