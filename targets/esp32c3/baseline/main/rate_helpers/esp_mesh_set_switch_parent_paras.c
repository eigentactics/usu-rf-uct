/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_cfg_switch_parent[20];

typedef uint32_t __attribute__((__may_alias__)) mesh_word_t;
typedef uint32_t (*mesh_log_timestamp_t)(void);
typedef void (*mesh_log_write_t)(unsigned, const char *, const char *, ...);

uint32_t esp_mesh_set_switch_parent_paras(uint32_t arg)
{
    if (arg == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_write_t log_write = (mesh_log_write_t)osi[83];
                if (log_write != 0) {
                    static const char tag[] = "mesh";
                    mesh_log_timestamp_t timestamp =
                        (mesh_log_timestamp_t)osi[85];

                    uint32_t now = timestamp();
                    log_write(3u, tag, "I (%d) %s: %s %u null args\n",
                              (int)now, tag, "mesh.c", 2547u);
                }
            }
        }
        return 0x4008u;
    }

    const volatile mesh_word_t *src =
        (const volatile mesh_word_t *)(uintptr_t)arg;
    volatile mesh_word_t *dst =
        (volatile mesh_word_t *)(void *)g_mesh_cfg_switch_parent;
    uint32_t value = src[1];

    if (value + 119u <= 118u) {
        uint32_t first = src[0];
        if (first <= 4999u || first >= UINT32_C(0x80000000))
            return 0x4008u;

        dst[1] = value;
        dst[0] = first;
    }

    value = src[1];
    if (value + 119u <= 118u)
        dst[1] = value;

    value = src[2];
    if (value & UINT32_C(0x80000000))
        dst[2] = value;

    value = src[4];
    if (value & UINT32_C(0x80000000))
        dst[4] = value;

    value = src[3];
    if (value & UINT32_C(0x80000000))
        dst[3] = value;

    return 0;
}
