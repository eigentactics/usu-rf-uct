# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "main.c" PRIV_REQUIRES esp_wifi nvs_flash esp_event esp_netif esp_timer
                       esp_driver_usb_serial_jtag)
