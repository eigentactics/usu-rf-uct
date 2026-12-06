# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# Receive-only S3 board-to-board listener for the libphy A/B (targets/esp32s3/phy_ab/README.md).
cmake_minimum_required(VERSION 3.22)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(s3_phy_listen)
