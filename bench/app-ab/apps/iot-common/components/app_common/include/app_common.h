/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_netif.h"
#include "esp_wifi.h"

/* Same function as run_ab.py's blob_bytes() and tls_server.py. */
static inline uint8_t blob_byte(uint32_t i)
{
    return (uint8_t)((i * 31u) ^ (i >> 8) ^ (i >> 16));
}

/* The test CA (PEM, NUL-terminated). */
extern const char app_ca_pem[] asm("_binary_ca_pem_start");

/* NVS, netif, event loop, then the station on CONFIG_APP_WIFI_SSID. With apsta, the mode is
 * WIFI_MODE_APSTA and the caller configures the AP side before app_wifi_start(). */
void app_wifi_init(bool apsta);
void app_wifi_start(void);
/* Block until the station has an IPv4 address (or timeout_ms passes). */
bool app_wifi_wait_ip(int timeout_ms);
bool app_wifi_has_ip(void);
esp_netif_t *app_sta_netif(void);
esp_netif_t *app_ap_netif(void);
/* A task printing "APP status ..." every period_ms; extra() appends app fields. */
void app_status_start(int period_ms, void (*extra)(char *buf, size_t size));
uint32_t app_crc32(const void *data, size_t length);
