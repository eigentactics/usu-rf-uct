/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * libcore.a(misc_nvs.o): the 60-byte block behind g_misc_nvs. misc_nvs.o
 * also reads g_wifi_menuconfig.nvs_enable (wifi_menuconfig.h).
 */
#ifndef CORE_MISC_NVS_H
#define CORE_MISC_NVS_H

#include <stddef.h>
#include <stdint.h>

#include "wifi_menuconfig.h"

#ifndef ESP_OK
#define ESP_OK 0
#endif
#ifndef ESP_ERR_NO_MEM
#define ESP_ERR_NO_MEM 0x101
#endif

/* _nvs_open() mode argument (nvs_open_mode_t NVS_READWRITE). */
#define MISC_NVS_READWRITE 1

/* Allocated by misc_nvs_load() with _malloc_internal(60), then zeroed. */
struct misc_nvs {
    uint8_t reserved_0[4];
    uint32_t wps_type;   /* esp_wifi_get_wps_type_internal / wifi_set_wps_type_process */
    uint32_t wps_status; /* esp_wifi_get_wps_status_internal / wifi_set_wps_status_process */
    uint8_t reserved_12[44];
    uint32_t nvs_handle; /* _nvs_open("misc", ...) out handle, passed to _nvs_close */
};

_Static_assert(offsetof(struct misc_nvs, wps_type) == 4, "wps_type");
_Static_assert(offsetof(struct misc_nvs, wps_status) == 8, "wps_status");
_Static_assert(offsetof(struct misc_nvs, nvs_handle) == 56, "nvs_handle");
_Static_assert(sizeof(struct misc_nvs) == 60, "misc_nvs_load allocates 60 bytes");

extern struct misc_nvs *g_misc_nvs;
extern uint8_t g_misc_nvs_init;

int misc_nvs_load(int reuse);
int misc_nvs_deinit(void);

#endif
