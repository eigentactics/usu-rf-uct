/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#pragma once

#include <stdbool.h>
#include "esp_wifi.h"

void scan_getter_probe_init(wifi_init_config_t *config);
bool scan_getter_probe_run(void);
