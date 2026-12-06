# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# A plain ESP-IDF project: builds on its own with idf.py. bench/app-ab/build.sh uses only
# main/ and sdkconfig.defaults to build it as the retail and the reconstructed image.
cmake_minimum_required(VERSION 3.22)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(http_station_pmdiag)
