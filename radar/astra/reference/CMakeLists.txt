# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
cmake_minimum_required(VERSION 3.22)
if(NOT PAIR_DIR OR NOT EXISTS "${PAIR_DIR}/pair.h")
    message(FATAL_ERROR "Supply PAIR_DIR with the private pair.h described in README.md")
endif()
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(reference)
