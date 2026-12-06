/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ie_deinit_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct mesh_deinit_command {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    void *arg;
    uint8_t reserved_16[8];
};

_Static_assert(sizeof(struct mesh_deinit_command) == 24, "Expected RV32 ILP32 layout");
_Static_assert(offsetof(struct mesh_deinit_command, handler) == 4, "Handler offset");
_Static_assert(offsetof(struct mesh_deinit_command, field_8) == 8, "Field 8 offset");
_Static_assert(offsetof(struct mesh_deinit_command, field_10) == 10, "Field 10 offset");
_Static_assert(offsetof(struct mesh_deinit_command, arg) == 12, "Argument offset");

int esp_wifi_vnd_mesh_deinit(void *arg)
{
    if (!wifi_init_completed())
        return 0x3001;

    if (g_ic[0x1e9] <= 1)
        return 0x3002;

    if (arg == NULL)
        return 0x102;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    struct mesh_deinit_command *cmd = zalloc(sizeof(*cmd));
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 56;
    cmd->field_8 = 0;
    cmd->field_10 = 0;
    cmd->arg = arg;
    cmd->handler = wifi_mesh_ie_deinit_progress;

    return ieee80211_ioctl(cmd);
}
