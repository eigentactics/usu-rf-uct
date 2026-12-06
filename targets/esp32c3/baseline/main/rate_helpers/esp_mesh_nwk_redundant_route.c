/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_conn[712];
extern uint8_t mesh_multi_send_ack[14];

extern int32_t esp_mesh_get_child_idx(const uint8_t *addr);
extern uint32_t esp_mesh_process_redundant_subchildren(int32_t child_idx,
                                                       uint32_t arg1,
                                                       uint32_t arg2);
extern uint32_t esp_mesh_send_rtable_request(const uint8_t *addr);
extern uint32_t esp_mesh_send_rtable_ack(uint8_t arg, const uint8_t *addr);
extern const char *nwk_event_id2str(uint32_t event_id);

typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t esp_mesh_nwk_redundant_route(uint32_t arg)
{
    const uint8_t *event = (const uint8_t *)(uintptr_t)arg;
    uint32_t result;

    if (arg == 0) {
        if (g_log_level > 2u) {
            void **osi = g_osi_funcs_p;
            if (osi != 0) {
                mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                if (log != 0) {
                    int timestamp = (int)((mesh_timestamp_fn)osi[340 / 4])();
                    log(3u, mesh_tag, "I (%d) %s: %s %u null args\n",
                        timestamp, mesh_tag, "mesh_route.c", 1887u);
                }
            }
        }
        return UINT32_C(0x4008);
    }

    const uint8_t *addr = event + 10;

    if (event[6] != 0) {
        int32_t child_idx = esp_mesh_get_child_idx(addr);
        if (child_idx < 0 || child_idx >= g_mesh_ext_cfg[189])
            return UINT32_MAX;

        if (event[8] == 1 && event[9] == 0) {
            result = esp_mesh_process_redundant_subchildren(child_idx, 0u, 0u);
        } else {
            result = esp_mesh_send_rtable_request(addr);

            if (g_log_level > 2u) {
                void **osi = g_osi_funcs_p;
                if (osi != 0) {
                    mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
                    if (log != 0) {
                        int timestamp = (int)((mesh_timestamp_fn)osi[340 / 4])();
                        const char *name = nwk_event_id2str(load_le32(event));
                        log(3u, mesh_tag,
                            "I (%d) %s: <%s>send request to child "
                            "%02x:%02x:%02x:%02x:%02x:%02x, err:0x%x\n",
                            timestamp, mesh_tag, name,
                            (unsigned)addr[0], (unsigned)addr[1],
                            (unsigned)addr[2], (unsigned)addr[3],
                            (unsigned)addr[4], (unsigned)addr[5],
                            (unsigned)result);
                    }
                }
            }
        }

        g_mesh_conn[(uint32_t)child_idx * 64u + 40u] = 1;
        return result;
    }

    result = esp_mesh_send_rtable_ack(event[16], addr);
    if (g_log_level > 2u) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            mesh_log_fn log = (mesh_log_fn)osi[332 / 4];
            if (log != 0) {
                int timestamp = (int)((mesh_timestamp_fn)osi[340 / 4])();
                const char *name = nwk_event_id2str(load_le32(event));
                int pidx = mesh_multi_send_ack[6] & 0x7f;
                log(3u, mesh_tag,
                    "I (%d) %s: <%s>send ack(pidx:%d) to parent "
                    "%02x:%02x:%02x:%02x:%02x:%02x, err:0x%x\n\n",
                    timestamp, mesh_tag, name, pidx,
                    (unsigned)addr[0], (unsigned)addr[1],
                    (unsigned)addr[2], (unsigned)addr[3],
                    (unsigned)addr[4], (unsigned)addr[5],
                    (unsigned)result);
            }
        }
    }
    return result;
}
