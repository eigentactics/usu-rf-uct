/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_vote_invalid_list[8];
extern uint32_t s_vote_rc_times;
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_mesh_last_rcandidate[12] __attribute__((aligned(4)));
extern uint8_t s_mesh_root_addr[6];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern uint8_t g_mesh_self_map_addr[6];
extern uint8_t g_mesh_self_sta_addr[6];
extern uint8_t g_is_mesh_started;
extern uint8_t g_is_root_fixed;
extern uint32_t g_mesh_is_root;
extern uint32_t g_mesh_cfg_vote_percent;
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;

extern void esp_mesh_ap_list_clear(uint8_t *);
extern uint32_t esp_mesh_ap_list_find_invalid(
    unsigned, uint8_t *, uint8_t *, uint32_t);
extern uint32_t esp_mesh_match_self(const uint8_t *);
extern void mesh_set_root_candidate(const uint8_t *, int, unsigned, unsigned);
extern void mesh_set_root_candidate_ie(const uint8_t *, int, unsigned, unsigned);
extern void mesh_find_root_competitor(
    unsigned, uint8_t *, uint8_t *, uint16_t *, uint16_t *, uint32_t);
extern void mesh_process_root_candidate(unsigned, uint16_t *, uint16_t *);
extern const char *mesh_ie_type2str(unsigned);
extern void esp_mesh_send_root_switch(const uint8_t *, unsigned, uint32_t);
extern int esp_mesh_get_layer(void);

extern void *call_memset(void *, int, size_t) __asm__("memset");
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");

/* RV32 soft-float ABI: a single-precision argument occupies one GPR. */
extern uint32_t vote_uint_to_float(uint32_t) __asm__("__floatunsisf");
extern uint32_t vote_float_div(uint32_t, uint32_t) __asm__("__divsf3");
extern double vote_float_to_double(uint32_t) __asm__("__extendsfdf2");
extern int vote_float_ge(uint32_t, uint32_t) __asm__("__gesf2");

typedef uint32_t (*timestamp_fn)(void);
typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t alias_u32 __attribute__((may_alias));

static const char mesh_tag[] = "mesh";
static const char parent_file[] = "mesh_parent.c";
static const char invalid_fmt[] = "E (%d) %s: [%s,%d] pandora\n\n";
static const char switch_fmt[] =
    "I (%d) %s: %d<MESH_PKT_ROOT_SWITCH_REQ>layer:%d, "
    "lost current root, stop vote\n";
static const char vote_fmt[] =
    "I (%d) %s: [VOTE:%d]%s, vote[%d%s]"
    "[%02x:%02x:%02x:%02x:%02x:%02x,%d], "
    "self[%02x:%02x:%02x:%02x:%02x:%02x,%d,reason:%d,votes:%d,%s]"
    "[mine:%d,voter:%d(%.02f)percent:%.02f]"
    "[%d,%d,%02x:%02x:%02x:%02x:%02x:%02x]\n\n";

static inline unsigned load_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static inline int32_t load_le_i32(const uint8_t *p)
{
    return (int32_t)((uint32_t)p[0] |
                     ((uint32_t)p[1] << 8) |
                     ((uint32_t)p[2] << 16) |
                     ((uint32_t)p[3] << 24));
}

static inline uint32_t vote_fraction(uint16_t mine, uint16_t voters)
{
    uint32_t numerator = vote_uint_to_float(mine);
    uint32_t denominator = vote_uint_to_float(voters);
    return vote_float_div(numerator, denominator);
}

static void log_invalid(unsigned line)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        log_fn log = (log_fn)osi[83];
        if (log != NULL) {
            uint32_t now = ((timestamp_fn)osi[85])();
            log(1, mesh_tag, invalid_fmt, now, mesh_tag, parent_file, line);
        }
    }
}

#define MAC_VALUES(p) \
    (unsigned)(p)[0], (unsigned)(p)[1], (unsigned)(p)[2], \
    (unsigned)(p)[3], (unsigned)(p)[4], (unsigned)(p)[5]

static void log_vote(uint32_t mode, const uint16_t *mine, const uint16_t *voters)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi == NULL)
        return;
    log_fn log = (log_fn)osi[83];
    if (log == NULL)
        return;

    uint32_t now = ((timestamp_fn)osi[85])();
    uint32_t round = s_vote_rc_times;
    const char *source = mode == 2 ? "by children" : "by root";
    unsigned reason = g_mesh_ie[45];
    const char *expire = (g_mesh_ie[30] & 16) != 0 ? ", expire" : "";

    unsigned vote_mac[6] = { MAC_VALUES(g_mesh_ie + 38) };
    unsigned ie_type = g_mesh_ie[7];
    int self_rssi = (int8_t)g_mesh_ie[29];
    unsigned self_reason = g_mesh_ie[50];
    int vote_rssi = (int8_t)g_mesh_ie[44];
    unsigned self_mac[6] = { MAC_VALUES(g_mesh_self_sta_addr) };
    unsigned self_votes = load_le16(g_mesh_ie + 48);
    const char *type_name = mesh_ie_type2str(ie_type);

    uint16_t total = *voters;
    uint16_t own = *mine;
    double fraction = total != 0
        ? vote_float_to_double(vote_fraction(own, total)) : 0.0;

    unsigned candidate_mac[6] = { MAC_VALUES(s_mesh_rcandidate) };
    unsigned candidate_votes = load_le16(s_mesh_rcandidate + 8);
    unsigned candidate_reason = s_mesh_rcandidate[7];
    double threshold = vote_float_to_double(g_mesh_cfg_vote_percent);

    log(3, mesh_tag, vote_fmt, now, mesh_tag, round, source, reason, expire,
        MAC_VALUES(vote_mac), vote_rssi, MAC_VALUES(self_mac), self_rssi,
        self_reason, self_votes, type_name, (unsigned)own, (unsigned)total,
        fraction, threshold, candidate_reason, candidate_votes,
        MAC_VALUES(candidate_mac));
}

#undef MAC_VALUES

static void log_missing_root(void)
{
    if (g_log_level <= 2)
        return;

    void **osi = g_osi_funcs_p;
    if (osi != NULL) {
        log_fn log = (log_fn)osi[83];
        if (log != NULL) {
            uint32_t now = ((timestamp_fn)osi[85])();
            int layer = esp_mesh_get_layer();
            log(3, mesh_tag, switch_fmt, now, mesh_tag, 668, layer);
        }
    }
}

/* The binary consumes the incoming a0 as a mode despite the void prototype.
   The entry shim leaves a0 intact and gives it a name in the C body. */
uint32_t mesh_vote_root_candidate(void);
static uint32_t vote_root_candidate_body(uint32_t mode)
    __asm__("mesh_vote_root_candidate_body") __attribute__((used, noinline));

__asm__(
    ".pushsection .text.mesh_vote_root_candidate,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl mesh_vote_root_candidate\n"
    ".type mesh_vote_root_candidate,@function\n"
    "mesh_vote_root_candidate:\n"
    "tail mesh_vote_root_candidate_body\n"
    ".size mesh_vote_root_candidate, .-mesh_vote_root_candidate\n"
    ".popsection\n"
);

static uint32_t vote_root_candidate_body(uint32_t mode)
{
    uint16_t mine = 0;
    uint16_t voters = 0;

    if ((s_parent_map_list[4] | s_parent_idle_list[4]) == 0)
        return UINT32_MAX;

    if (s_vote_rc_times == 0) {
        esp_mesh_ap_list_clear(s_vote_expire_list);
        esp_mesh_ap_list_clear(s_vote_invalid_list);
        alias_u32 *last = (alias_u32 *)(void *)s_mesh_last_rcandidate;
        last[0] = 0;
        last[1] = 0;
        last[2] = 0;

        if (mode == 1 && g_mesh_ie[7] != 0)
            mesh_set_root_candidate(g_mesh_self_map_addr,
                                    (int8_t)g_mesh_ie[29], 128, 1);
    }
    ++s_vote_rc_times;

    uint16_t *mine_out;
    if (mode == 1 || (mode == 2 && g_mesh_ie[7] == 0)) {
        mine_out = &mine;
        mesh_find_root_competitor(1, s_parent_map_list, s_parent_idle_list,
                                  mine_out, &voters, mode);
        uint32_t matches_self = esp_mesh_match_self(s_mesh_rcandidate);
        int self_rssi = (int8_t)g_mesh_ie[29];
        if (matches_self != 0 || (int8_t)s_mesh_rcandidate[6] < self_rssi) {
            mesh_set_root_candidate_ie(g_mesh_self_map_addr, self_rssi, 128, 1);
        } else {
            mesh_set_root_candidate_ie(s_mesh_rcandidate,
                                       (int8_t)s_mesh_rcandidate[6],
                                       s_mesh_rcandidate[7], 1);
        }
    } else {
        mine_out = NULL;
        if (mode == 2 && g_mesh_ie[45] == 128)
            mesh_set_root_candidate_ie(NULL, 0, 0, 1);

        mesh_find_root_competitor(1, s_parent_map_list, s_parent_idle_list,
                                  NULL, &voters, mode);
        mesh_set_root_candidate_ie(s_mesh_rcandidate,
                                   (int8_t)s_mesh_rcandidate[6],
                                   s_mesh_rcandidate[7], 1);
    }

    mesh_process_root_candidate(1, mine_out, &voters);
    log_vote(mode, &mine, &voters);

    _Alignas(4) uint8_t invalid_key[108];
    call_memset(invalid_key + 4, 0, 104);
    for (unsigned i = 0; i < 6; ++i)
        invalid_key[i] = s_mesh_rcandidate[i];

    if (esp_mesh_ap_list_find_invalid(3, s_vote_invalid_list, invalid_key,
                                     s_vote_rc_times) != 0)
        log_invalid(646);

    if (mode == 2 && g_mesh_ie[45] == 128 && g_is_mesh_started != 0) {
        log_invalid(653);
        return UINT32_MAX;
    }

    int32_t round = (int32_t)s_vote_rc_times;
    if (round <= 14)
        return UINT32_MAX;

    if (*(const unsigned char *)&g_mesh_is_root == 0 && voters > 1) {
        uint32_t fraction = vote_fraction(mine, voters);
        if (vote_float_ge(fraction, g_mesh_cfg_vote_percent) >= 0) {
            if (call_memcmp(s_mesh_root_addr, MESH_ZERO_ADDR, 6) != 0)
                esp_mesh_send_root_switch(s_mesh_root_addr, 0, mode);
            else
                log_missing_root();

            uint8_t flags = g_mesh_ext_vote_state[0];
            if ((flags & 4) == 0 && g_is_root_fixed == 0) {
                g_mesh_ext_vote_state[0] = flags | 4;
                g_mesh_ie[50] = 0;
            }
            return 0;
        }
    }

    int32_t limit = load_le_i32(g_mesh_ext_vote_state + 12);
    if (limit > 0 && round >= limit)
        s_vote_rc_times = 0;
    return UINT32_MAX;
}
