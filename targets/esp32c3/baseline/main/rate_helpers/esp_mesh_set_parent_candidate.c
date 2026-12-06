/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_parent_candidate_set_progress(void *);
extern int ieee80211_ioctl(void *);

struct mesh_parent_candidate_cmd {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*progress)(void *);
    uint16_t zero_8;
    uint8_t zero_10;
    uint8_t reserved_11;
    const void *candidate;
    uint8_t reserved_16[4];
    uint32_t *args;
};

int esp_mesh_set_parent_candidate(const void *candidate, uint32_t arg1,
                                  uint32_t arg2)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[0x1e9] <= 1)
        return 0x3002;
    if (candidate == NULL)
        return 0x102;

    uint32_t args[2] = {arg1, arg2};
    void *(*zalloc)(size_t) = (void *(*)(size_t))g_osi_funcs_p[93];
    struct mesh_parent_candidate_cmd *cmd = zalloc(24);

    if (cmd != NULL) {
        cmd->opcode = 69;
        cmd->progress = wifi_mesh_parent_candidate_set_progress;
        cmd->zero_8 = 0;
        cmd->zero_10 = 0;
        cmd->candidate = candidate;
        cmd->args = args;
        (void)ieee80211_ioctl(cmd);
    }

    return 0;
}
