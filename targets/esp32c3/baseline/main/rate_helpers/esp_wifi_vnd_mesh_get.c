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
extern int wifi_mesh_ie_get_progress(void *);
extern int ieee80211_ioctl(void *);

typedef void *(*zalloc_fn)(size_t);

struct mesh_get_cmd {
    uint8_t opcode;
    uint8_t reserved_01[3];
    int (*handler)(void *);
    uint16_t field_08;
    uint8_t field_10;
    uint8_t reserved_11;
    void *output;
    uint8_t reserved_16[4];
    uint16_t *length;
};

_Static_assert(sizeof(struct mesh_get_cmd) == 24, "command size");
_Static_assert(offsetof(struct mesh_get_cmd, handler) == 4, "handler offset");
_Static_assert(offsetof(struct mesh_get_cmd, field_08) == 8, "field offset");
_Static_assert(offsetof(struct mesh_get_cmd, field_10) == 10, "field offset");
_Static_assert(offsetof(struct mesh_get_cmd, output) == 12, "output offset");
_Static_assert(offsetof(struct mesh_get_cmd, length) == 20, "length offset");

int esp_wifi_vnd_mesh_get(void *output, uint16_t *length)
{
    if (!wifi_init_completed())
        return 0x3001;
    if (g_ic[489] <= 1)
        return 0x3002;
    if (output == NULL)
        return 0x102;

    uint32_t mesh_state;
    memcpy(&mesh_state, g_ic + 116, sizeof(mesh_state));
    if (mesh_state == 0)
        return -1;

    memset(output, 0, 58);
    if (length != NULL) {
        /* The original clears four bytes despite the declared pointer type. */
        unsigned char *bytes = (unsigned char *)length;
        bytes[0] = 0;
        bytes[1] = 0;
        bytes[2] = 0;
        bytes[3] = 0;
    }

    zalloc_fn zalloc = (zalloc_fn)g_osi_funcs_p[372 / sizeof(void *)];
    struct mesh_get_cmd *cmd = zalloc(sizeof(*cmd));
    if (cmd == NULL)
        return 0x101;

    cmd->opcode = 54;
    cmd->field_08 = 0;
    cmd->field_10 = 0;
    cmd->length = length;
    cmd->output = output;
    cmd->handler = wifi_mesh_ie_get_progress;
    return ieee80211_ioctl(cmd);
}
