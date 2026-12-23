# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
# Wi-Fi peer board for the candidates-03 steps of tools/check-wifi-workloads.sh (C3_PEER_STA_MAC,
# C3_PEER_AP_MAC, C3_PEER_MESH): stock ESP-IDF on a second C3, not a test subject.
#   default:       ESP-NOW answering peer and hidden FTM-responder SoftAP;
#   C3_PEER_MESH:  an ESP-WIFI-MESH node that joins the board's fixed-root mesh.
# Every identity (MACs, SSIDs, the one board it answers) comes from the build environment, so none
# is committed. The rig channel defaults to 1; channel 11 is refused; TX power is capped at 10 dBm.
cmake_minimum_required(VERSION 3.22)
set(C3_PEER_CHANNEL "$ENV{C3_PEER_CHANNEL}" CACHE STRING "Rig channel the peer's SoftAP (and so ESP-NOW) runs on")
if(C3_PEER_CHANNEL STREQUAL "")
    set(C3_PEER_CHANNEL 1)
endif()
if(NOT C3_PEER_CHANNEL MATCHES "^([1-9]|1[0-3])$" OR C3_PEER_CHANNEL EQUAL 11)
    message(FATAL_ERROR "C3_PEER_CHANNEL must be 1-13 and never 11")
endif()
foreach(name IN ITEMS AP_MAC STA_MAC BOARD_MAC SSID)
    set(C3_PEER_${name} "$ENV{C3_PEER_${name}}" CACHE STRING "from the environment")
    if(C3_PEER_${name} STREQUAL "")
        message(FATAL_ERROR "set C3_PEER_${name} in the environment (no identity is committed)")
    endif()
endforeach()
foreach(name IN ITEMS AP_MAC STA_MAC)
    if(NOT C3_PEER_${name} MATCHES "^[0-9a-fA-F][26aAeE]:[0-9a-fA-F][0-9a-fA-F]:[0-9a-fA-F][0-9a-fA-F]:[0-9a-fA-F][0-9a-fA-F]:[0-9a-fA-F][0-9a-fA-F]:[0-9a-fA-F][0-9a-fA-F]$")
        message(FATAL_ERROR "C3_PEER_${name} must be a locally administered unicast MAC")
    endif()
endforeach()
set(C3_PEER_TX_DBM "$ENV{C3_PEER_TX_DBM}" CACHE STRING "Max TX power in dBm (2-10)")
if(C3_PEER_TX_DBM STREQUAL "")
    set(C3_PEER_TX_DBM 10)
endif()
if(NOT C3_PEER_TX_DBM MATCHES "^([2-9]|10)$")
    message(FATAL_ERROR "C3_PEER_TX_DBM must be 2-10")
endif()
option(C3_PEER_MESH "Build the mesh node peer instead of the ESP-NOW/FTM peer" OFF)
set(C3_PEER_ROUTER_SSID "$ENV{C3_PEER_ROUTER_SSID}" CACHE STRING "The rig AP the mesh root uses as its router")
set(C3_PEER_ROUTER_PSK "$ENV{C3_PEER_ROUTER_PSK}" CACHE STRING "The rig AP's PSK")
if(C3_PEER_MESH AND C3_PEER_ROUTER_SSID STREQUAL "")
    message(FATAL_ERROR "C3_PEER_MESH needs C3_PEER_ROUTER_SSID in the environment")
endif()
# Mesh scenarios (C3_MESH_SCENARIOS on the board): per-round mesh ID and mesh-AP password, never committed.
set(C3_PEER_MESH_ID "$ENV{C3_PEER_MESH_ID}" CACHE STRING "Mesh ID xx:xx:xx:xx:xx:xx for the mesh scenarios; empty for candidates-03")
set(C3_PEER_MESH_PSK "$ENV{C3_PEER_MESH_PSK}" CACHE STRING "Mesh-AP password for the mesh scenarios")
if(NOT C3_PEER_MESH_ID STREQUAL "" AND (NOT C3_PEER_MESH_ID MATCHES "^[0-9a-f][26ae]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]$" OR C3_PEER_MESH_PSK STREQUAL ""))
    message(FATAL_ERROR "C3_PEER_MESH_ID must be a locally administered lower-case MAC and needs C3_PEER_MESH_PSK")
endif()
option(C3_PEER_MESH_PS "Mesh scenarios: mesh power save on the peer node (scenario c)" OFF)
option(C3_PEER_MESH_ROOT "Mesh scenarios: the peer is the fixed root (scenario b)" OFF)
option(C3_PEER_MESH_SELF "Mesh scenarios: self-organised, no fixed root, the router is the rig AP (scenario x)" OFF)
option(C3_PEER_MESH_FOLLOW "Mesh scenarios: the peer child follows the root's channel switch (scenario w)" OFF)
option(C3_PEER_MESH_LAYERS3 "Mesh scenarios: max layer 3 (QUEUE-2 S5 redesign)" OFF)
option(C3_PEER_MESH_LAYERS4 "Mesh scenarios: max layer 4 (QUEUE-2 S5 redo)" OFF)
option(C3_PEER_MESH_TXSTEP_UP "Mesh scenarios: start at 2 dBm, step up to the cap 150 s after mesh start (QUEUE-2 S5 TX steering)" OFF)
option(C3_PEER_MESH_TXSTEP_DOWN "Mesh scenarios: step down from the cap to 2 dBm 150 s after mesh start (QUEUE-2 S5 TX steering)" OFF)
option(C3_PEER_MESH_SLOTS2 "Mesh scenarios: two mesh-AP child slots (QUEUE-2 S5 redesign)" OFF)
option(C3_PEER_MESH_NOCONFLICT "Mesh scenarios: esp_mesh_allow_root_conflicts(false) before esp_mesh_start (QUEUE-2 S4 B redo, qs4c/qs4d)" OFF)
option(C3_PEER_MESH_BI1000 "Mesh scenarios: esp_mesh_set_beacon_interval(1000) before esp_mesh_start (QUEUE-2 S4)" OFF)
option(C3_PEER_MESH_ROUTER_BSSID "Mesh scenarios: the mesh config carries the rig AP's BSSID as router BSSID (scenario m4)" OFF)
# Scenario z9 (n80-triage Q4): an open SoftAP (SSID C3_PEER_SSID, MAC C3_PEER_AP_MAC, rig channel) whose beacons and probe
# responses carry a standard OWE Transition Mode element (esp_wifi_set_vendor_ie, OUI 50:6F:9A type 0x1C) naming
# the rig's OWE BSS (C3_PEER_OWE_BSSID, C3_PEER_ROUTER_SSID). Peer configuration through a public API, not injection.
option(C3_PEER_OWE_OPEN "Open SoftAP advertising an OWE Transition Mode element (scenario z9)" OFF)
set(C3_PEER_OWE_BSSID "$ENV{C3_PEER_OWE_BSSID}" CACHE STRING "The rig OWE BSS's BSSID (scenario z9)")
# Scenario z5 (board queue item 5): a station on the board's own SoftAP (SSID/PSK C3_PEER_ROUTER_SSID/_PSK, WPA2
# or SAE as the SoftAP offers, LR protocol bit on) that sends a frame every 200 ms to C3_PEER_RELAY_MAC (the rig
# card, also a station of that SoftAP) and rejoins whenever it is dropped.
option(C3_PEER_STA_RELAY "Station on the board's SoftAP, relaying to C3_PEER_RELAY_MAC (scenario z5)" OFF)
# Scenario z8 (n80-triage Q2): with C3_PEER_STA_RELAY, the lead station also sends every fifth frame to the broadcast
# address, sends 10 ESP-NOW frames to C3_PEER_TARGET_AP_MAC (the board's SoftAP) 5 s after its first join, runs
# max-modem power save with listen interval 10, and 75 s after its first join resets once without deauthentication.
option(C3_PEER_Q2_LEAD "Scenario z8 lead station (needs C3_PEER_STA_RELAY and C3_PEER_TARGET_AP_MAC)" OFF)
# n80 QUEUE-2 S1: with C3_PEER_STA_RELAY, the station sends nothing, sets max-modem power save (listen interval 10)
# 10 s after joining, and 45 s after its first join resets once without deauthentication and rejoins (SAE where offered).
option(C3_PEER_S1 "QUEUE-2 S1 power-save station (needs C3_PEER_STA_RELAY; not with C3_PEER_Q2_LEAD)" OFF)
set(C3_PEER_TARGET_AP_MAC "$ENV{C3_PEER_TARGET_AP_MAC}" CACHE STRING "The board's SoftAP MAC (scenario z8)")
set(C3_PEER_RELAY_MAC "$ENV{C3_PEER_RELAY_MAC}" CACHE STRING "Unicast destination of the relayed frames (scenario z5)")
if(C3_PEER_STA_RELAY AND (C3_PEER_ROUTER_SSID STREQUAL "" OR C3_PEER_ROUTER_PSK STREQUAL "" OR
                          NOT C3_PEER_RELAY_MAC MATCHES "^[0-9a-f][02468ace]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]$"))
    message(FATAL_ERROR "C3_PEER_STA_RELAY needs C3_PEER_ROUTER_SSID/_PSK and a unicast lower-case C3_PEER_RELAY_MAC")
endif()
if(C3_PEER_Q2_LEAD AND (NOT C3_PEER_STA_RELAY OR NOT C3_PEER_TARGET_AP_MAC MATCHES "^[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]$"))
    message(FATAL_ERROR "C3_PEER_Q2_LEAD needs C3_PEER_STA_RELAY and a lower-case C3_PEER_TARGET_AP_MAC")
endif()
if(C3_PEER_S1 AND (NOT C3_PEER_STA_RELAY OR C3_PEER_Q2_LEAD))
    message(FATAL_ERROR "C3_PEER_S1 needs C3_PEER_STA_RELAY and excludes C3_PEER_Q2_LEAD")
endif()
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(c3_wifi_peer)
