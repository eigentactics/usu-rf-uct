# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "ble_soak.c"
                       PRIV_REQUIRES bt esp_timer nvs_flash esp_driver_usb_serial_jtag)
