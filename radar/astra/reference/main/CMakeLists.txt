# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
idf_component_register(SRCS "main.c"
    PRIV_INCLUDE_DIRS "${PAIR_DIR}" "../../../../targets/esp32c3/baseline/main/rate_helpers"
    PRIV_REQUIRES esp_wifi esp_event esp_timer esp_driver_usb_serial_jtag esp_phy heap)
