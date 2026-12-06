/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_topology;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

typedef void (*mesh_log_fn)(int, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_log_names[] = "mesh_wifi.c\0mesh";
static const char invalid_option_format[] =
    "I (%d) %s: %d[recv]ttl, invalid option:%d, len:%d\n";
static const char pandora_format[] =
    "E (%d) %s: [%s,%d] pandora\n\n";

static uint32_t read_le16(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

uint32_t mesh_topo_get_ttl(void *header, void *option,
                           uint32_t unused2, uint32_t unused3)
{
    (void)unused2;
    (void)unused3;

    if (g_mesh_topology == 0)
        return ((const unsigned char *)header)[4];

    const unsigned char *opt = option;
    if (opt[0] == 6 && read_le16(opt + 1) == 2)
        return read_le16(opt + 3);

    const char *tag = mesh_log_names + 12;
    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0 && osi[83] != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            int timestamp = (int)((mesh_timestamp_fn)osi[85])();
            int len = (int)read_le16(opt + 1);
            int type = opt[0];
            log(3, tag, invalid_option_format, timestamp, tag, 250, type, len);
        }
    }

    void **osi = g_osi_funcs_p;
    if (osi != 0 && osi[83] != 0) {
        mesh_log_fn log = (mesh_log_fn)osi[83];
        int timestamp = (int)((mesh_timestamp_fn)osi[85])();
        log(1, tag, pandora_format, timestamp, tag, mesh_log_names, 252);
    }

    return UINT32_MAX;
}
