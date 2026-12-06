/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include "esp_err.h"

// Wi-Fi ioctl callback installed by esp_wifi_scan_get_ap_record.
esp_err_t wifi_get_ap_record_process(const void *request);
