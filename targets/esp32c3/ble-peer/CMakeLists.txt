# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# BLE central peer for the BLE board workload (tools/ble_peer_check.py): stock ESP-IDF NimBLE on a
# second C3, in place of a host Bluetooth adapter. Not a test subject.
cmake_minimum_required(VERSION 3.22)
set(SDKCONFIG_DEFAULTS "${CMAKE_CURRENT_LIST_DIR}/sdkconfig.defaults")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(c3_ble_peer)
