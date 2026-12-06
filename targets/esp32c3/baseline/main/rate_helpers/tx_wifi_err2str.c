/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Names of the ESP-WIFI-MESH Wi-Fi TX errors 80..96, from the relocations of
 * retail mesh_utilities.o's CSWTCH.69 switch table (87..89 have no name). */
static const char unknown[] = "Unknown";
static const char *const tx_wifi_err_names[17] = {
    "MESH_ERR_WIFI_NOT_ASSOC",   "MESH_ERR_WIFI_TX_DISALLOW",
    "MESH_ERR_WIFI_POST_FAIL",   "MESH_ERR_WIFI_TXQ_FULL",
    "MESH_ERR_WIFI_NO_MEMORY",   "MESH_ERR_WIFI_INTERFACE",
    "MESH_ERR_WIFI_CONN_NULL",   unknown,
    unknown,                     unknown,
    "MESH_ERR_WIFI_STATE_INIT",  "MESH_ERR_WIFI_STATE_SCAN",
    "MESH_ERR_WIFI_STATE_AUTH",  "MESH_ERR_WIFI_STATE_ASSOC",
    "MESH_ERR_WIFI_STATE_CAC",   "MESH_ERR_WIFI_STATE_CSA",
    "MESH_ERR_WIFI_STATE_SLEEP",
};

uint32_t tx_wifi_err2str(uint32_t code)
{
    if (code - UINT32_C(80) <= UINT32_C(16))
        return (uint32_t)(uintptr_t)tx_wifi_err_names[code - UINT32_C(80)];
    return (uint32_t)(uintptr_t)unknown;
}
