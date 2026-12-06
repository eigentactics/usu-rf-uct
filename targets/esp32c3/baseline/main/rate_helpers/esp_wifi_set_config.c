/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ioctl.h"
#include "net80211/osi_funcs.h"

extern int wifi_set_config_process(void *);

#define WIFI_CONFIG_SIZE 184        /* sizeof(wifi_config_t) */

/*
 * The request is a wifi_ioctl_req extended by one wifi_config_t (208
 * bytes); the copy starts at +20 (arg3), where wifi_set_config_process
 * reads it. arg.bytes[0] is the interface.
 */
struct wifi_set_config_req {
    union {
        struct wifi_ioctl_req req;
        struct {
            uint8_t head[offsetof(struct wifi_ioctl_req, arg3)];
            uint8_t config[WIFI_CONFIG_SIZE];
        };
    };
    uint8_t reserved_204[4];
};

_Static_assert(offsetof(struct wifi_set_config_req, config) == 20, "config");
_Static_assert(sizeof(struct wifi_set_config_req) ==
               sizeof(struct wifi_ioctl_req) + WIFI_CONFIG_SIZE, "request size");

int esp_wifi_set_config(uint32_t interface, const void *config)
{
    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (interface >= WIFI_IF_MAX)
        return ESP_ERR_WIFI_IF;
    if (config == NULL)
        return ESP_ERR_INVALID_ARG;

    struct wifi_set_config_req *request = g_osi_funcs_p->_wifi_zalloc(sizeof *request);
    if (request == NULL)
        return ESP_ERR_NO_MEM;

    struct wifi_ioctl_req *req = &request->req;
    req->cmd = WIFI_IOCTL_SET_CONFIG;
    req->arg.bytes[0] = (uint8_t)interface;
    req->handler = wifi_set_config_process;
    req->arg.bytes[1] = 0;
    req->arg.bytes[2] = 0;
    req->arg2.u32 = 0;
    memcpy(request->config, config, sizeof request->config);

    return ieee80211_ioctl(req);
}
