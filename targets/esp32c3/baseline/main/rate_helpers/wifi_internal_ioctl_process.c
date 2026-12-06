/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);

/* Internal ioctl dispatch table (ieee80211_ioctl.o data), three entries. */
#define WIFI_INTERNAL_IOCTL_NUM 3

extern struct {
    uint32_t cmd;
    int (*fn)(void *);
} s_ioctl_table[WIFI_INTERNAL_IOCTL_NUM];

/* WIFI_IOCTL_INTERNAL_IOCTL: arg2 is the internal command, arg3 its argument. */
int wifi_internal_ioctl_process(void *request)
{
    const struct wifi_ioctl_req *req = request;
    void *arg;
    uint32_t cmd;

    memcpy(&arg, &req->arg3, sizeof arg);
    memcpy(&cmd, &req->arg2, sizeof cmd);

    if (arg == NULL) {
        wifi_log(1, 2, 1, "ioctl: null param");
        return ESP_ERR_INVALID_ARG;
    }

    if (cmd > WIFI_INTERNAL_IOCTL_NUM - 1u) {
        wifi_log(1, 2, 1, "ioctl: invalid cmd(%d)", (int)cmd);
        return ESP_ERR_INVALID_ARG;
    }

    for (size_t i = 0; i < WIFI_INTERNAL_IOCTL_NUM; ++i) {
        if (s_ioctl_table[i].cmd == cmd) {
            int (*fn)(void *) = s_ioctl_table[i].fn;
            if (fn != NULL)
                return fn(arg);
        }
    }

    wifi_log(1, 2, 1, "ioctl: unsupported ioctl cmd=%d", (int)cmd);
    return ESP_ERR_INVALID_ARG;
}
