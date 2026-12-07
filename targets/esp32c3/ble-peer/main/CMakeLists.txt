# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: Apache-2.0
idf_component_register(SRCS "peer.c" PRIV_REQUIRES bt esp_driver_usb_serial_jtag esp_hw_support)
# The only addresses the peer may connect to: the bench's own boards (BT MACs, ";"-separated),
# from the build environment so none is committed. Empty refuses every connection.
set(C3_PEER_ALLOW "$ENV{C3_PEER_ALLOW}")
if(C3_PEER_ALLOW STREQUAL "")
    # A reconfigure without the variable (e.g. idf.py flash after a tree update) would otherwise
    # silently build a peer that refuses every board.
    message(FATAL_ERROR "set C3_PEER_ALLOW to the bench boards' BT addresses (aa:bb:cc:dd:ee:ff;...)")
endif()
string(REPLACE ";" "," allow_list "${C3_PEER_ALLOW}")
string(REPLACE ":" "" allow_list "${allow_list}")
target_compile_definitions(${COMPONENT_LIB} PRIVATE "C3_PEER_ALLOW=\"${allow_list}\"")
