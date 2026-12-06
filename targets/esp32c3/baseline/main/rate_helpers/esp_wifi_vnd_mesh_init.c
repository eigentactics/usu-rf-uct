/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_ie_init_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct mesh_init_command {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint8_t value;
    uint8_t zero_9;
    uint8_t zero_10;
    uint8_t reserved_11;
    void *first;
    uint8_t reserved_16[4];
    void *second;
};

_Static_assert(offsetof(struct mesh_init_command, handler) == 4, "handler offset");
_Static_assert(offsetof(struct mesh_init_command, value) == 8, "value offset");
_Static_assert(offsetof(struct mesh_init_command, first) == 12, "first pointer offset");
_Static_assert(offsetof(struct mesh_init_command, second) == 20, "second pointer offset");
_Static_assert(sizeof(struct mesh_init_command) == 24, "command size");

int esp_wifi_vnd_mesh_init(void *first, void *second, uint32_t value)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[0x1e9] <= 1)
        return 0x3002;
    if (first == NULL || second == NULL)
        return 0x102;

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / 4];
    struct mesh_init_command *cmd = zalloc(sizeof(*cmd));
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 55;
    cmd->value = (uint8_t)value;
    cmd->zero_9 = 0;
    cmd->zero_10 = 0;
    cmd->second = second;
    cmd->first = first;
    cmd->handler = wifi_mesh_ie_init_progress;
    return ieee80211_ioctl(cmd);
}
