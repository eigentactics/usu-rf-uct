/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern const uint8_t ieee80211_ethbroadcast[6];

extern int wifi_init_completed(void);
extern int wifi_ap_remove_sta_node_process(void *);
extern int ieee80211_ioctl(void *);

struct mesh_map_deauth_cmd {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*process)(void *);
    uint16_t field_8;
    uint8_t reason;
    uint8_t reserved_11;
    uint8_t *address;
    uint8_t reserved_16[8];
};

_Static_assert(sizeof(struct mesh_map_deauth_cmd) == 24, "command size");
_Static_assert(offsetof(struct mesh_map_deauth_cmd, process) == 4, "process offset");
_Static_assert(offsetof(struct mesh_map_deauth_cmd, field_8) == 8, "field offset");
_Static_assert(offsetof(struct mesh_map_deauth_cmd, reason) == 10, "reason offset");
_Static_assert(offsetof(struct mesh_map_deauth_cmd, address) == 12, "address offset");

int esp_mesh_map_deauth(const uint8_t *address, uint8_t reason)
{
    uint8_t local_address[6];

    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    memcpy(local_address, address ? address : ieee80211_ethbroadcast,
           sizeof local_address);

    void *(*zalloc)(size_t) =
        (void *(*)(size_t))g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_map_deauth_cmd *cmd = zalloc(sizeof *cmd);
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 94;
    cmd->process = wifi_ap_remove_sta_node_process;
    cmd->field_8 = 0;
    cmd->reason = reason;
    cmd->address = local_address;

    return ieee80211_ioctl(cmd);
}
