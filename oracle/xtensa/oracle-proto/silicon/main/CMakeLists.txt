# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# Radio-silent conformance image: no Wi-Fi/BT component is required or initialised.
# xv.S comes from ../../gen_vectors.py (run build.sh first; the copy step below takes it from vectors/).
configure_file(${CMAKE_CURRENT_LIST_DIR}/../../vectors/xv.S ${CMAKE_CURRENT_BINARY_DIR}/xv.S COPYONLY)
idf_component_register(SRCS "main.c" "torture_O2.c" "torture_Os.c" "torture_O0.c" "probes_si.S" "${CMAKE_CURRENT_BINARY_DIR}/xv.S"
                       INCLUDE_DIRS "."
                       REQUIRES esp_system esp_app_format)
set_source_files_properties(torture_O2.c PROPERTIES COMPILE_OPTIONS "-O2;-mlongcalls")
set_source_files_properties(torture_Os.c PROPERTIES COMPILE_OPTIONS "-Os;-mlongcalls")
set_source_files_properties(torture_O0.c PROPERTIES COMPILE_OPTIONS "-O0;-mlongcalls")
