/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_vote_state[28];
extern const char *nwk_event_id2str(uint32_t);

typedef void (*mesh_log_fn)(uint32_t, const char *, const char *, ...);
typedef uint32_t (*mesh_log_timestamp_fn)(void);
typedef uint32_t mesh_alias_u32 __attribute__((__may_alias__));

uint32_t mesh_nwk_process_scan_request(uint32_t event, void *request,
                                       uint32_t unused)
{
    static const char tag[] = "mesh";
    static const char empty[] = "";
    static const char passive_fmt[] =
        "I (%d) %s: <MESH_NWK_SCAN_REQ_PASSIVE>unexpected, disconnected, "
        "ignore request from %s\n";
    static const char passive_vote_fmt[] =
        "I (%d) %s: <MESH_NWK_SCAN_REQ_PASSIVE>unexpected, disconnected, "
        "ignore request from %s%s%s%s\n";

    (void)unused;

    if (event == 31u || event == 32u) {
        mesh_alias_u32 *words = request;
        words[0] = 32u;
        words[1] = 6u;
    } else if (event != 23u) {
        return 0;
    }

    if (g_log_level <= 2u)
        return 0;

    void **osi = g_osi_funcs_p;
    if (!osi)
        return 0;

    mesh_log_fn log_write = (mesh_log_fn)osi[332 / 4];
    if (!log_write)
        return 0;

    mesh_log_timestamp_fn log_timestamp = (mesh_log_timestamp_fn)osi[340 / 4];
    uint32_t timestamp = log_timestamp();
    const char *event_name = nwk_event_id2str(event);

    if (event == 23u) {
        log_write(3u, tag, passive_fmt, timestamp, tag, event_name);
    } else {
        uint8_t vote = g_mesh_ext_vote_state[0];
        log_write(3u, tag, passive_vote_fmt, timestamp, tag, event_name,
                  (vote & 1u) ? ", vote started" : empty,
                  (vote & 4u) ? ", vote stopped" : empty,
                  (vote & 2u) ? ", from scan" : empty);
    }

    return 0;
}
