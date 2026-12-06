/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_mesh_nvs_settings;
extern uint32_t g_log_level;
extern uint32_t g_mesh_cfg_vote_percent;
extern uint8_t g_mesh_ext_cfg[208];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_self_sta_addr[6];
extern void **g_osi_funcs_p;

extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_root_children_list[8];
extern uint8_t s_history_root_backoff;
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t mesh_ps_cnt[6];

extern uint32_t esp_mesh_compute_my_votes(void *);
extern void esp_mesh_ap_list_clear(void *);
extern void *mesh_select_router(void *);

extern float votes_to_float(uint32_t) __asm__("__floatunsisf");
extern float vote_divide(float, float) __asm__("__divsf3");
extern int vote_compare_ge(float, float) __asm__("__gesf2");
extern double vote_extend(float) __asm__("__extendsfdf2");

typedef uint16_t mesh_halfword __attribute__((__may_alias__));
typedef void (*mesh_log_fn)(int, const char *, const char *, ...);
typedef int32_t (*mesh_log_time_fn)(void);

static const char mesh_tag[] = "mesh";
static const char pre_vote_format[] =
    "I (%d) %s: %d<pre>my_vote_num:%d, "
    "voter_num/max_connection:%d, 2nd_layer_count:%d\n";
static const char scan_vote_format[] =
    "I (%d) %s: [SCAN:%d]self[%02x:%02x:%02x:%02x:%02x:%02x,%d]"
    "[mine:%d, voter:%d(%.02f)percent:%.02f]"
    "[%d,%d,%02x:%02x:%02x:%02x:%02x:%02x]\n\n";

static float float_from_bits(uint32_t bits)
{
    union {
        uint32_t bits;
        float value;
    } u = { .bits = bits };
    return u.value;
}

uint32_t mesh_nwk_process_nvs_settings(void *first, void *second,
                                       uint32_t unused2, uint32_t unused3)
{
    uint8_t *record = first;
    const uint8_t *other = second;
    /* The relocations access the symbol's storage, not its pointer value. */
    uint8_t *nvs = (uint8_t *)&g_mesh_nvs_settings;

    (void)unused2;
    (void)unused3;

    if (!record || !other)
        return 0;

    if (record[2] != 0)
        goto reset;

    uint16_t state = *(const mesh_halfword *)nvs;
    if (state == 1 && nvs[2] == 0)
        goto reset;
    if (record[3] != 0 || state != 1)
        return 0;

    unsigned map_count = s_parent_map_list[4];
    if (map_count == 0 || (g_mesh_ext_vote_state[0] & 1u) != 0)
        return 0;

    uint8_t backoff = (uint8_t)(s_history_root_backoff + 1u);
    s_history_root_backoff = backoff;
    if (backoff > 10)
        goto reset;

    if (s_parent_root_children_list[4] == 0 &&
        (map_count != 1 || other[1] == 0))
        return 0;

    unsigned votes = (uint16_t)esp_mesh_compute_my_votes(
        s_parent_root_children_list);
    unsigned max_connections = g_mesh_ext_cfg[189];

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            int32_t time = ((mesh_log_time_fn)osi[85])();
            log(3, mesh_tag, pre_vote_format, time, mesh_tag, 1138,
                (int)votes, (int)max_connections,
                (int)s_parent_root_children_list[4]);
        }
    }

    esp_mesh_ap_list_clear(s_parent_root_children_list);
    if (votes == 0)
        return 0;

    const uint8_t *router = mesh_select_router(s_parent_map_list);
    if (!router)
        return 0;

    float vote_count = votes_to_float(votes);
    float connection_count = votes_to_float(max_connections);
    float ratio = vote_divide(vote_count, connection_count);
    if (vote_compare_ge(ratio, float_from_bits(g_mesh_cfg_vote_percent)) < 0)
        return 0;

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi && osi[83]) {
            mesh_log_fn log = (mesh_log_fn)osi[83];
            int32_t time = ((mesh_log_time_fn)osi[85])();

            unsigned mac0 = g_mesh_self_sta_addr[0];
            unsigned mac1 = g_mesh_self_sta_addr[1];
            int scan_count = *(const mesh_halfword *)mesh_ps_cnt;
            unsigned candidate0 = s_mesh_rcandidate[0];
            unsigned candidate1 = s_mesh_rcandidate[1];
            unsigned candidate2 = s_mesh_rcandidate[2];
            unsigned candidate3 = s_mesh_rcandidate[3];
            unsigned candidate4 = s_mesh_rcandidate[4];
            unsigned candidate5 = s_mesh_rcandidate[5];
            int candidate_byte = s_mesh_rcandidate[7];
            int candidate_halfword =
                *(const mesh_halfword *)(s_mesh_rcandidate + 8);

            double percent = vote_extend(
                float_from_bits(g_mesh_cfg_vote_percent));
            double vote_ratio = vote_extend(ratio);

            log(3, mesh_tag, scan_vote_format, time, mesh_tag, scan_count,
                mac0, mac1, (unsigned)g_mesh_self_sta_addr[2],
                (unsigned)g_mesh_self_sta_addr[3],
                (unsigned)g_mesh_self_sta_addr[4],
                (unsigned)g_mesh_self_sta_addr[5], (int)(int8_t)router[44],
                (int)votes, (int)max_connections, vote_ratio, percent,
                candidate_byte, candidate_halfword, candidate0, candidate1,
                candidate2, candidate3, candidate4, candidate5);
        }
    }

    return (uint32_t)(uintptr_t)router;

reset:
    *(mesh_halfword *)record = 0;
    *(mesh_halfword *)nvs = 0;
    s_history_root_backoff = 0;
    nvs[2] = 0;
    return 0;
}
