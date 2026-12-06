/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t s_mesh_rcandidate[10];

extern void mesh_set_root_candidate(void *, int32_t, uint32_t, uint32_t);

typedef void *mesh_pointer_word __attribute__((__may_alias__));
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef void (*mesh_log_write_fn)(unsigned, const char *, const char *, ...);

static uint16_t mesh_load_le16(const uint8_t *p)
{
    return (uint16_t)((unsigned)p[0] | ((unsigned)p[1] << 8));
}

uint32_t mesh_init_rcandidate(void *first, void *scan, uint32_t mode)
{
    if (first == 0 || mode == 2) {
        const uint8_t *scan_bytes = scan;
        void *candidate = *(const mesh_pointer_word *)scan_bytes;

        if (candidate != 0 && scan_bytes[4] != 0) {
            const uint8_t *ie = *(const mesh_pointer_word *)
                ((const uint8_t *)candidate + 92);
            uint16_t votes = (uint16_t)(mesh_load_le16(ie + 48) + 1u);

            mesh_set_root_candidate(candidate, (int8_t)ie[29], 127u, votes);
        }
    } else if (mode == 1 && g_mesh_ie[7] != 0) {
        mesh_set_root_candidate(g_mesh_self_map_addr,
                                (int8_t)g_mesh_ie[29], 128u, 1u);
    }

    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;

        if (osi != 0) {
            mesh_log_write_fn log_write = (mesh_log_write_fn)osi[83];

            if (log_write != 0) {
                static const char tag[] = "mesh";
                uint32_t timestamp = ((mesh_log_timestamp_fn)osi[85])();
                const uint8_t *rc = s_mesh_rcandidate;

                log_write(3u, tag,
                          "I (%d) %s: %d%sinit rc[ttl:%d/votes:%d]"
                          "[%02x:%02x:%02x:%02x:%02x:%02x,%d]\n",
                          (int32_t)timestamp, tag, 6916,
                          first != 0 ? "[VOTE]" : "[SCAN]",
                          (int)rc[7], (int)mesh_load_le16(rc + 8),
                          (unsigned)rc[0], (unsigned)rc[1], (unsigned)rc[2],
                          (unsigned)rc[3], (unsigned)rc[4], (unsigned)rc[5],
                          (int)(int8_t)rc[6]);
            }
        }
    }

    return 0;
}
