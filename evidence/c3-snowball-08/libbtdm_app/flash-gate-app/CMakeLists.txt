# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
# Minimal BLE controller app for the libbtdm_app_flash.a archive gate (flash_gate.py).
# Default build: sdkconfig.defaults (CONFIG_BT_ENABLED=y only). Positive control:
#   -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.flash-only"
cmake_minimum_required(VERSION 3.22)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
idf_build_set_property(MINIMAL_BUILD ON)
project(flash_gate)
