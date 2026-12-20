# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "peer.c" PRIV_REQUIRES esp_wifi esp_event nvs_flash esp_netif)
foreach(name IN ITEMS AP_MAC STA_MAC BOARD_MAC)
    string(REPLACE ":" ",0x" bytes "0x${C3_PEER_${name}}")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_PEER_${name}_BYTES=${bytes}")
endforeach()
target_compile_definitions(${COMPONENT_LIB} PRIVATE
    C3_PEER_CHANNEL=${C3_PEER_CHANNEL} "C3_PEER_SSID=\"${C3_PEER_SSID}\"" C3_PEER_TX_DBM=${C3_PEER_TX_DBM})
if(C3_PEER_MESH)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PEER_MESH
        "C3_PEER_ROUTER_SSID=\"${C3_PEER_ROUTER_SSID}\"" "C3_PEER_ROUTER_PSK=\"${C3_PEER_ROUTER_PSK}\"")
    if(NOT C3_PEER_MESH_ID STREQUAL "")
        string(REPLACE ":" ",0x" mesh_id "0x${C3_PEER_MESH_ID}")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_PEER_MESH_ID_BYTES=${mesh_id}"
            "C3_PEER_MESH_PSK=\"${C3_PEER_MESH_PSK}\"")
    endif()
    if(C3_PEER_MESH_PS)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PEER_MESH_PS)
    endif()
    if(C3_PEER_MESH_ROOT)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PEER_MESH_ROOT)
    endif()
    if(C3_PEER_MESH_FOLLOW)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE C3_PEER_MESH_FOLLOW)
    endif()
endif()
