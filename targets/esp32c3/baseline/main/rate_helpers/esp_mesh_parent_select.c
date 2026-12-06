/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t mesh_ps_cnt[6];
extern uint8_t s_mesh_last_rcandidate[12];
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_vote_invalid_list[8];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t s_history_root_backoff;
extern uint8_t s_rssi_backoff_times;
extern uint8_t s_layer_backoff_times;
extern uint32_t mesh_w51_max_voter_num_33;
extern uint32_t s_vote_ps_times;
extern uint32_t retry_attemps;
extern uint8_t g_mesh_cfg_attemps[16];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint32_t s_extra_scan_attempts;
extern uint8_t g_mesh_ie[58];
extern uint32_t g_mesh_cfg_vote_percent;
extern uint8_t mesh_w51_s_final_struggle_32;
extern void *g_mesh_nvs_settings;

extern void clear_parent(void)
    __asm__("esp_mesh_clear_parent.constprop.0.isra.0");
extern void esp_mesh_ap_list_clear(void *);
extern void mesh_parent_check_root_conflict(void *);
extern uint8_t *mesh_nwk_process_nvs_settings(void *, void *);
extern uint8_t *mesh_select_router(void *);
extern uint8_t *mesh_select_parent(void *, void *, void *);
extern uint32_t esp_mesh_is_switch_parent(void *);
extern uint32_t esp_mesh_set_parent_candidate_config(void *);
extern void mesh_set_root_candidate_ie(const void *, int, unsigned, unsigned);
extern void mesh_find_root_competitor(unsigned, void *, void *,
                                      uint16_t *, uint16_t *, unsigned);
extern uint32_t esp_mesh_match_self(const void *);
extern void mesh_process_root_candidate(unsigned, uint16_t *, uint16_t *);
extern uint32_t esp_mesh_is_roots_found(void);
extern const char *mesh_ie_type2str(unsigned);
extern uint32_t esp_mesh_ap_list_find_invalid(unsigned, void *, void *, uint32_t);
extern void esp_mesh_nvs_set_layer(unsigned);
extern void esp_mesh_nvs_set_assoc(unsigned);
extern uint32_t mesh_parent_select_done(void *, unsigned, unsigned);
extern void esp_mesh_push_to_nwk_queue(void *, unsigned);

extern void *mesh_memset(void *, int, size_t) __asm__("memset");

/* Soft-float ABI: these aliases carry the raw register representations. */
extern uint32_t rv_floatunsisf(uint32_t) __asm__("__floatunsisf");
extern uint32_t rv_divsf3(uint32_t, uint32_t) __asm__("__divsf3");
extern uint64_t rv_extendsfdf2(uint32_t) __asm__("__extendsfdf2");
extern int32_t rv_ltsf2(uint32_t, uint32_t) __asm__("__ltsf2");

typedef void (*mesh_logger)(unsigned, const char *, const char *, ...);
typedef uint32_t (*mesh_timestamp)(void);

static const char tag[] = "mesh";
static const char source_file[] = "mesh_parent.c";
static const char empty[] = "";

static mesh_logger get_logger(bool check_level, void ***table)
{
    void **ops;

    if (check_level && g_log_level <= 2)
        return NULL;
    ops = g_osi_funcs_p;
    if (ops == NULL)
        return NULL;
    *table = ops;
    return (mesh_logger)ops[83];
}

static uint32_t log_time(void **table)
{
    return ((mesh_timestamp)table[85])();
}

static uint16_t load16(const void *addr)
{
    const uint8_t *p = addr;
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t load32(const void *addr)
{
    const uint8_t *p = addr;
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void store16(void *addr, uint16_t value)
{
    uint8_t *p = addr;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store32(void *addr, uint32_t value)
{
    uint8_t *p = addr;
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static uint32_t vote_ratio(unsigned mine, unsigned voters)
{
    uint32_t numerator = rv_floatunsisf(mine);
    uint32_t denominator = rv_floatunsisf(voters);
    return rv_divsf3(numerator, denominator);
}

static double double_from_bits(uint64_t bits)
{
    union {
        uint64_t bits;
        double value;
    } u;
    u.bits = bits;
    return u.value;
}

#define MAC_ARGS(p) (p)[0], (p)[1], (p)[2], (p)[3], (p)[4], (p)[5]

static void log_scan(const uint8_t *candidate, const uint16_t *votes,
                     unsigned voters)
{
    void **table;
    mesh_logger log = get_logger(true, &table);
    if (log == NULL)
        return;

    uint32_t now = log_time(table);
    uint32_t scans = s_vote_ps_times;
    uint32_t limit = load32(g_mesh_cfg_attemps);
    const char *extra = s_extra_scan_attempts != 0 ? "+x+" : empty;
    unsigned last_state = s_mesh_last_rcandidate[9];
    const char *expire = (g_mesh_ie[30] & 16) != 0 ? ",expire" : empty;
    uint8_t ie_mac[6] = { MAC_ARGS(g_mesh_ie + 31) };
    int ie_rssi = (int8_t)g_mesh_ie[37];
    uint8_t self_mac[6] = { MAC_ARGS(g_mesh_self_sta_addr) };
    int router_rssi = (int8_t)candidate[44];
    unsigned reason = g_mesh_ie[50];
    unsigned ie_votes = load16(g_mesh_ie + 48);
    const char *type = mesh_ie_type2str(g_mesh_ie[7]);
    unsigned mine = votes[0];
    double ratio = 0.0;

    if (voters != 0)
        ratio = double_from_bits(rv_extendsfdf2(vote_ratio(mine, voters)));

    uint8_t rc_mac[6] = { MAC_ARGS(s_mesh_rcandidate) };
    unsigned rc_votes = load16(s_mesh_rcandidate + 8);
    unsigned rc_type = s_mesh_rcandidate[7];
    double percent = double_from_bits(rv_extendsfdf2(g_mesh_cfg_vote_percent));

    log(3, tag,
        "I (%d) %s: [SCAN:%d/%d%s]rc[%d%s]"
        "[%02x:%02x:%02x:%02x:%02x:%02x,%d], "
        "self[%02x:%02x:%02x:%02x:%02x:%02x,%d,reason:%d,votes:%d,%s]"
        "[mine:%d,voter:%d(%.02f)percent:%.02f]"
        "[%d,%d,%02x:%02x:%02x:%02x:%02x:%02x]\n\n",
        now, tag, scans, limit, extra, last_state, expire,
        MAC_ARGS(ie_mac), ie_rssi, MAC_ARGS(self_mac), router_rssi,
        reason, ie_votes, type, mine, voters, ratio, percent,
        rc_type, rc_votes, MAC_ARGS(rc_mac));
}

uint32_t esp_mesh_parent_select(void *arg0, void *arg1, void *arg2, void *arg3)
{
    uint8_t *request = arg0;
    uint8_t *candidate;
    bool from_nvs;
    bool root_path;
    void **table;
    mesh_logger log;
    struct {
        uint16_t votes[2];
        uint32_t invalid_key[27];
        uint32_t message[46];
    } work;

    (void)arg2;
    (void)arg3;

    if (request == NULL) {
        log = get_logger(true, &table);
        if (log != NULL) {
            uint32_t now = log_time(table);
            log(3, tag, "I (%d) %s: %s %u null args\n",
                now, tag, source_file, 1178u);
        }
        return UINT32_C(0x4008);
    }

    mesh_memset(work.message, 0, 184);
    uint16_t scans = load16(mesh_ps_cnt);
    work.votes[0] = 0;
    work.votes[1] = 0;

    if (scans == 0) {
        if (request[5] == 0)
            clear_parent();
        store32(s_mesh_last_rcandidate, 0);
        store32(s_mesh_last_rcandidate + 4, 0);
        store32(s_mesh_last_rcandidate + 8, 0);
        esp_mesh_ap_list_clear(s_vote_expire_list);
        esp_mesh_ap_list_clear(s_vote_invalid_list);
    }

    store16(mesh_ps_cnt, (uint16_t)(load16(mesh_ps_cnt) + 1));
    mesh_parent_check_root_conflict(s_parent_map_list);
    candidate = mesh_nwk_process_nvs_settings(request, arg1);
    from_nvs = candidate != NULL;

    if (candidate == NULL) {
        if ((request[2] == 0 && load16(request) == 2 &&
             (load32(g_mesh_ext_vote_state) & 3u) == 3u) ||
            request[6] != 0) {
            candidate = mesh_select_router(s_parent_map_list);
        } else if (s_history_root_backoff == 0) {
            candidate = mesh_select_parent(s_parent_map_list,
                                           s_parent_idle_list, request);
        }
    }

    if (candidate == NULL) {
        mesh_ps_cnt[4]++;
        bool no_request_mode = request[3] == 0;
        log = get_logger(true, &table);
        if (log != NULL) {
            uint32_t now = log_time(table);
            unsigned backoff = no_request_mode ? s_history_root_backoff : 0;
            const char *suffix = request[5] != 0 ? "[weak]" : empty;
            unsigned total = load16(mesh_ps_cnt);
            unsigned root = load16(mesh_ps_cnt + 2);
            unsigned fail = mesh_ps_cnt[4];
            unsigned normal = mesh_ps_cnt[5];

            if (no_request_mode) {
                log(3, tag,
                    "I (%d) %s: [FAIL][%d]root:%d, fail:%d, normal:%d, "
                    "<pre>backoff:%d%s\n\n",
                    now, tag, total, root, fail, normal, backoff, suffix);
            } else {
                log(3, tag,
                    "I (%d) %s: [FAIL][%d]root:%d, fail:%d, normal:%d%s\n\n",
                    now, tag, total, root, fail, normal, suffix);
            }
        }
        if (request[5] == 0)
            return UINT32_C(0x400e);
        goto reset_monitor;
    }

    if (request[5] != 0) {
        if (esp_mesh_is_switch_parent(candidate) != 0)
            return esp_mesh_set_parent_candidate_config(candidate);
        goto reset_monitor;
    }

    if (load32(candidate + 92) == 0) {
        store16(mesh_ps_cnt + 2, (uint16_t)(load16(mesh_ps_cnt + 2) + 1));
        root_path = true;
    } else {
        mesh_ps_cnt[5]++;
        root_path = from_nvs;
    }

    if (root_path && request[3] == 0 && !from_nvs) {
        bool choose_existing;
        unsigned voters;

        s_vote_ps_times++;
        if (s_parent_map_list[4] == 1 && s_parent_idle_list[4] == 0) {
            mesh_set_root_candidate_ie(g_mesh_self_map_addr,
                                       (int8_t)candidate[44], 128, 0);
            log = get_logger(true, &table);
            if (log != NULL) {
                uint32_t now = log_time(table);
                log(3, tag,
                    "I (%d) %s: %d[SCAN]init rc"
                    "[%02x:%02x:%02x:%02x:%02x:%02x,%d], mine:%d, voter:%d\n",
                    now, tag, 1328, MAC_ARGS(g_mesh_self_map_addr),
                    (int8_t)candidate[44], 0, 0);
            }
        } else {
            mesh_find_root_competitor(0, s_parent_map_list, s_parent_idle_list,
                                      &work.votes[0], &work.votes[1], 0);
        }

        if (work.votes[0] != 0 || work.votes[1] != 0) {
            retry_attemps = 0;
            choose_existing = true;
        } else {
            uint32_t next = retry_attemps + 1;
            uint32_t limit = load32(g_mesh_cfg_attemps);
            retry_attemps = next;
            choose_existing = (int32_t)next < (int32_t)limit;
        }

        if (!choose_existing) {
            mesh_set_root_candidate_ie(g_mesh_self_map_addr,
                                       (int8_t)candidate[44], 128, 0);
            retry_attemps = 0;
        } else if (esp_mesh_match_self(s_mesh_rcandidate) != 0) {
            mesh_set_root_candidate_ie(g_mesh_self_map_addr,
                                       (int8_t)candidate[44], 128, 0);
        } else {
            int router_rssi = (int8_t)candidate[44];
            int voted_rssi = (int8_t)s_mesh_rcandidate[6];

            if (voted_rssi >= router_rssi) {
                mesh_set_root_candidate_ie(s_mesh_rcandidate, voted_rssi,
                                           s_mesh_rcandidate[7], 0);
            } else {
                log = get_logger(true, &table);
                if (log != NULL) {
                    uint32_t now = log_time(table);
                    log(3, tag,
                        "I (%d) %s: %d, vote myself, router rssi:%d > "
                        "voted rc_rssi:%d\n",
                        now, tag, 1366, (int8_t)candidate[44],
                        (int8_t)s_mesh_rcandidate[6]);
                }
                mesh_set_root_candidate_ie(g_mesh_self_map_addr,
                                           (int8_t)candidate[44], 128, 0);
            }
        }

        mesh_process_root_candidate(0, &work.votes[0], &work.votes[1]);
        uint32_t max_voters = mesh_w51_max_voter_num_33;
        voters = work.votes[1];
        if ((int32_t)max_voters < (int32_t)voters)
            max_voters = voters;
        mesh_w51_max_voter_num_33 = max_voters;

        uint32_t limit = load32(g_mesh_cfg_attemps);
        uint32_t attempts = s_vote_ps_times;
        if ((int32_t)attempts >= (int32_t)limit && s_extra_scan_attempts == 0) {
            uint32_t extra = 0;
            s_extra_scan_attempts = attempts - limit;
            if (esp_mesh_is_roots_found() != 0) {
                extra = s_extra_scan_attempts + 30;
            } else if (work.votes[0] == voters &&
                       (int32_t)voters < (int32_t)mesh_w51_max_voter_num_33) {
                extra = s_extra_scan_attempts + 10;
            }
            limit = load32(g_mesh_cfg_attemps);
            s_extra_scan_attempts = extra;
            store32(g_mesh_cfg_attemps, limit + extra);
        }

        log_scan(candidate, work.votes, voters);

        mesh_memset(work.invalid_key + 1, 0, 104);
        work.invalid_key[0] = load32(s_mesh_rcandidate);
        store16(work.invalid_key + 1, load16(s_mesh_rcandidate + 4));

        if (esp_mesh_ap_list_find_invalid(3, s_vote_invalid_list,
                                          work.invalid_key, s_vote_ps_times) != 0) {
            log = get_logger(false, &table);
            if (log != NULL) {
                uint32_t now = log_time(table);
                log(1, tag, "E (%d) %s: [%s,%d] pandora\n\n",
                    now, tag, source_file, 1432);
            }
        }

        if (voters == 0)
            goto rescan;
        uint32_t ratio = vote_ratio(work.votes[0], voters);
        if (rv_ltsf2(ratio, g_mesh_cfg_vote_percent) < 0)
            goto rescan;
        limit = load32(g_mesh_cfg_attemps);
        if ((int32_t)s_vote_ps_times < (int32_t)limit)
            goto rescan;
    }

    if (root_path) {
        unsigned voters = work.votes[1];
        if ((int32_t)(3u * voters) < (int32_t)mesh_w51_max_voter_num_33) {
            log = get_logger(true, &table);
            if (log != NULL) {
                uint32_t now = log_time(table);
                const char *suffix =
                    (mesh_w51_s_final_struggle_32 != 0 || from_nvs)
                    ? empty : ", final struggle";
                log(3, tag,
                    "I (%d) %s: <root>my_vote_num:%d, voter_num:%d, "
                    "max_voter_num:%d%s\n\n",
                    now, tag, work.votes[0], voters,
                    mesh_w51_max_voter_num_33, suffix);
            }
            if (mesh_w51_s_final_struggle_32 == 0 && !from_nvs) {
                mesh_w51_s_final_struggle_32 = 1;
                goto rescan;
            }
        }
    }

    mesh_w51_s_final_struggle_32 = 0;
    s_history_root_backoff = 0;
    s_vote_ps_times = 0;
    uint32_t extra = s_extra_scan_attempts;
    uint32_t limit = load32(g_mesh_cfg_attemps);
    s_extra_scan_attempts = 0;
    uint8_t *nvs_symbol = (uint8_t *)&g_mesh_nvs_settings;
    store16(nvs_symbol, 0);
    store32(g_mesh_cfg_attemps, limit - extra);
    nvs_symbol[2] = 0;
    mesh_w51_max_voter_num_33 = 0;
    esp_mesh_nvs_set_layer(0);
    esp_mesh_nvs_set_assoc(0);

    uint32_t result = mesh_parent_select_done(candidate, work.votes[0],
                                             work.votes[1]);
    if (result == 0)
        store16(request, 0);
    return result;

rescan:
    work.message[0] = 6;
    esp_mesh_push_to_nwk_queue(work.message, 0);
    return UINT32_MAX;

reset_monitor:
    s_rssi_backoff_times = 0;
    store32(mesh_ps_cnt, 0);
    store16(mesh_ps_cnt + 4, 0);
    s_layer_backoff_times = 0;
    return UINT32_C(0x4033);
}
