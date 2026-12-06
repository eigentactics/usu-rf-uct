# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# Shared by the round-5 IoT apps (https-client, mqtt-client, ota-client, apsta-nat): Wi-Fi
# station bring-up with the same "APP" serial lines as http-station, a status line, the blob
# byte pattern and the test CA certificate.
#
# The CA certificate is generated per rig host (bench/app-ab/tls_server.py --make-certs)
# and passed in as C3_APP_TLS_CA=/path/to/ca.pem, identical for the retail and ours images.
set(ca "$ENV{C3_APP_TLS_CA}")
if(NOT ca)
    set(ca "${CMAKE_CURRENT_LIST_DIR}/no-ca/ca.pem")
endif()
idf_component_register(SRCS "app_common.c"
                       INCLUDE_DIRS "include"
                       REQUIRES esp_wifi esp_netif esp_event
                       PRIV_REQUIRES esp_timer nvs_flash esp_rom
                       EMBED_TXTFILES "${ca}")
