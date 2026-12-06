/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern int ieee80211_mesh_quick_init(void *, void *, uint8_t);
extern int esf_buf_setup_for_mesh(int);

int wifi_mesh_ie_init_progress(void *arg)
{
    if (arg == NULL)
        return ESP_ERR_INVALID_ARG;

    const unsigned char *bytes = arg;
    uint8_t flag = (uint8_t)(bytes[8] != 0);
    void *first;
    void *second;

    memcpy(&second, bytes + 20, sizeof second);
    memcpy(&first, bytes + 12, sizeof first);

    int rc = ieee80211_mesh_quick_init(first, second, flag);
    if (rc != 0)
        return rc;

    return esf_buf_setup_for_mesh(0);
}
