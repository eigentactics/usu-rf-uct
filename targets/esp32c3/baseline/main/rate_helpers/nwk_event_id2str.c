/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t nwk_event_id2str(uint32_t event_id)
{
    static const char *const names[48] = {
        [0]  = "parent selection",
        [1]  = "MESH_NWK_STA_START",
        [2]  = "MESH_NWK_STA_STOP",
        [3]  = "MESH_NWK_MAP_START",
        [4]  = "MESH_NWK_MAP_STOP",
        [5]  = "MESH_NWK_SCAN_REQ",
        [6]  = "MESH_NWK_SCAN_REQ_PASSIVE",
        [7]  = "MESH_NWK_SCAN_DONE",
        [8]  = "MESH_NWK_PARENT_SELECTION",
        [9]  = "MESH_NWK_PARENT_CONNECTED",
        [10] = "MESH_NWK_PARENT_DISCONNECTED",
        [11] = "MESH_NWK_PARENT_RECONNECT",
        [12] = "MESH_NWK_PARENT_STOPPED",
        [13] = "MESH_NWK_PARENT_ASSOCIE",
        [14] = "MESH_NWK_PARENT_SWITCH",
        [15] = "MESH_NWK_CHILD_CONNECTED",
        [16] = "MESH_NWK_CHILD_DISCONNECTED",
        [17] = "MESH_NWK_START_ANNOUNCE",
        [18] = "MESH_NWK_ROUTING_MONITOR",
        [19] = "MESH_NWK_ROUTING_ANNOUNCE",
        [20] = "MESH_NWK_MIE_CHANGE",
        [21] = "MESH_NWK_TIMER",
        [22] = "MESH_NWK_CYCLIC_FOUND",
        [23] = "MESH_NWK_WEAK_PARENT",
        [24] = "MESH_NWK_SELF_HEALING",
        [25] = "MESH_NWK_MAP_LEAF",
        [26] = "MESH_NWK_ROOT_ADDR",
        [27] = "MESH_NWK_ROOTS_DIRECT",
        [28] = "MESH_NWK_ROOTS_FORWARD",
        [29] = "MESH_NWK_ROOTS_YIELD",
        [30] = "MESH_NWK_ROOTS_GONE",
        [31] = "MESH_NEW_ROOT_VOTE_START",
        [32] = "MESH_NEW_ROOT_VOTE_DONE",
        [33] = "MESH_NEW_ROOT_SWITCH_REQ",
        [34] = "MESH_NEW_ROOT_SWITCH_ACK",
        [35] = "MESH_NWK_ROOT_TODS_STATE",
        [36] = "MESH_NWK_MAX",  /* retail CSWTCH.52 fills the hole with the default (.LC34) */
        [37] = "MESH_NWK_TX_RETRANSMIT",
        [38] = "MESH_NWK_CFG_ROOT_FIXED",
        [39] = "MESH_NWK_IO_CFG",
        [40] = "MESH_NWK_MAP_BEACON",
        [41] = "MESH_NWK_ROOTS_ELIMINATED",
        [42] = "MESH_NWK_CHANNEL_SWITCH",
        [43] = "MESH_NWK_LOOK_FOR_NETWORK",
        [44] = "MESH_NWK_ROUTER",
        [45] = "MESH_NWK_DESTROY",
        [46] = "MESH_NWK_ACTIVE_SWITCH_RESTART",
        [47] = "MESH_NWK_ACTIVE_SWITCH_STOP"
    };

    const char *name = event_id <= 47u ? names[event_id] : "MESH_NWK_MAX";
    return (uint32_t)(uintptr_t)name;
}
