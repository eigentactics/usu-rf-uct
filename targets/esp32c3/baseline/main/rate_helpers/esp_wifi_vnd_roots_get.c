/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t g_ic[];
extern void **g_osi_funcs_p;
extern int wifi_init_completed(void);
extern int wifi_mesh_roots_ie_get_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct roots_get_cmd {
    uint8_t opcode;
    uint8_t reserved_1[3];
    int (*handler)(void *);
    uint16_t field_8;
    uint8_t field_10;
    uint8_t reserved_11;
    void *arg;
    uint8_t reserved_16[8];
};

_Static_assert(offsetof(struct roots_get_cmd, handler) == 4, "handler offset");
_Static_assert(offsetof(struct roots_get_cmd, field_8) == 8, "field_8 offset");
_Static_assert(offsetof(struct roots_get_cmd, field_10) == 10, "field_10 offset");
_Static_assert(offsetof(struct roots_get_cmd, arg) == 12, "argument offset");
_Static_assert(sizeof(struct roots_get_cmd) == 24, "command size");
_Static_assert(sizeof(zalloc_fn) == 4, "allocator slot size");

int esp_wifi_vnd_roots_get(void *arg)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[489] <= 1)
        return 0x3002;
    if (arg == NULL)
        return 0x102;

    zalloc_fn zalloc;
    memcpy(&zalloc, (const unsigned char *)g_osi_funcs_p + 372, sizeof zalloc);

    struct roots_get_cmd *cmd = zalloc(sizeof *cmd);
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 65;
    cmd->field_8 = 0;
    cmd->field_10 = 0;
    cmd->arg = arg;
    cmd->handler = wifi_mesh_roots_ie_get_progress;

    return ieee80211_ioctl(cmd);
}
