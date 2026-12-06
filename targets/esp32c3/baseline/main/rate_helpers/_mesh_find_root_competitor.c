/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The supplied two-argument prototype does not match mesh_parent.o.
 * The entry point consumes a0 through a5, including a1, a2, and a4
 * in its initial validation. This definition preserves the six-register
 * RV32 ABI under the original symbol. A two-argument C call cannot
 * supply the inputs required by that ABI.
 */

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_mesh_ext_vote_state[28];
extern uint8_t g_mesh_ie[58];
extern uint8_t MESH_ZERO_ADDR[6];
extern uint32_t s_vote_rc_times;
extern uint32_t s_vote_ps_times;
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_mesh_last_rcandidate[12];
extern uint8_t s_vote_expire_list[8];
extern uint8_t s_vote_invalid_list[8];

extern uint32_t esp_mesh_match_self(const uint8_t *);
extern void esp_mesh_compute_votes(const uint8_t *, uint8_t *,
                                  uint32_t, uint32_t);
extern void mesh_add_invalid_rc(void *, const uint8_t *, uint32_t);
extern uint32_t esp_mesh_ap_list_find_expire(void *, void *);
extern uint32_t esp_mesh_ap_list_find_invalid(unsigned, void *, void *,
                                             uint32_t);
extern const char *mesh_ie_type2str(unsigned);
extern void mesh_process_same_root_candidate(const uint8_t *, int,
                                              unsigned, unsigned);
extern void mesh_set_root_candidate(const uint8_t *, int, unsigned, unsigned);

/* Keep the explicit library calls present in the original. */
extern int call_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *call_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern void *call_memset(void *, int, size_t) __asm__("memset");

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef void (*log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*timestamp_fn)(void);

struct ap_lookup {
    uint8_t addr[6];
    uint8_t reserved[86];
    uint8_t *ie;
    uint8_t tail[12];
};

_Static_assert(offsetof(struct ap_lookup, ie) == 92, "RV32 lookup layout");
_Static_assert(sizeof(struct ap_lookup) == 108, "RV32 lookup size");

struct competitor_scratch {
    _Alignas(4) uint8_t addr[6];
    _Alignas(4) uint8_t expiry_ie[60];
    struct ap_lookup query;
};

_Static_assert(offsetof(struct competitor_scratch, expiry_ie) == 8,
               "expiry IE offset");
_Static_assert(offsetof(struct competitor_scratch, query) == 68,
               "lookup offset");

static unsigned read_le16(const uint8_t *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static int signed_byte(uint8_t b)
{
    return b < 128u ? (int)b : (int)b - 256;
}

static void clear_candidate(void)
{
    *(alias_u32 *)(void *)(s_mesh_rcandidate + 4) = 0;
    *(alias_u32 *)(void *)s_mesh_rcandidate = 0;
    *(alias_u16 *)(void *)(s_mesh_rcandidate + 8) = 0;
    s_mesh_rcandidate[6] = (uint8_t)-120;
}

static void set_lookup_addr(struct ap_lookup *query, const uint8_t *addr)
{
    *(alias_u32 *)(void *)query->addr =
        *(const alias_u32 *)(const void *)addr;
    *(alias_u16 *)(void *)(query->addr + 4) =
        *(const alias_u16 *)(const void *)(addr + 4);
}

static uint32_t null_argument(unsigned line)
{
    if (g_log_level > 2u) {
        void **ops = g_osi_funcs_p;
        if (ops != NULL && ops[83] != NULL) {
            log_fn log = (log_fn)ops[83];
            uint32_t now = ((timestamp_fn)ops[85])();
            log(3u, "mesh", "I (%d) %s: %s %u null args\n",
                (int)now, "mesh", "mesh_parent.c", line);
        }
    }
    return UINT32_C(0x4008);
}

static void log_clear_candidate(uint32_t level, int expired,
                                const uint8_t *addr, const uint8_t *sender,
                                const uint8_t *ie)
{
    if (level <= 2u)
        return;

    void **ops = g_osi_funcs_p;
    if (ops == NULL || ops[83] == NULL)
        return;

    log_fn log = (log_fn)ops[83];
    uint32_t now = ((timestamp_fn)ops[85])();
    unsigned root[6] = { addr[0], addr[1], addr[2],
                         addr[3], addr[4], addr[5] };
    unsigned from[6] = { sender[0], sender[1], sender[2],
                         sender[3], sender[4], sender[5] };
    const char *type_name = mesh_ie_type2str(ie[7]);

    log(3u, "mesh",
        "I (%d) %s: %d, clear rc, %s[%02x:%02x:%02x:%02x:%02x:%02x], "
        "from <%02x:%02x:%02x:%02x:%02x:%02x, %s, ttl:%d, "
        "rc[%02x:%02x:%02x:%02x:%02x:%02x/%d], "
        "vote[%02x:%02x:%02x:%02x:%02x:%02x/%d]>\n",
        (int)now, "mesh", expired ? 0x1a4a : 0x1a51,
        expired ? "expire" : "invalid",
        root[0], root[1], root[2], root[3], root[4], root[5],
        from[0], from[1], from[2], from[3], from[4], from[5],
        type_name, (int)ie[45],
        (unsigned)ie[31], (unsigned)ie[32], (unsigned)ie[33],
        (unsigned)ie[34], (unsigned)ie[35], (unsigned)ie[36],
        signed_byte(ie[37]),
        (unsigned)ie[38], (unsigned)ie[39], (unsigned)ie[40],
        (unsigned)ie[41], (unsigned)ie[42], (unsigned)ie[43],
        signed_byte(ie[44]));
}

uint32_t _mesh_find_root_competitor(uint32_t mode, uint8_t *ie,
                                    const uint8_t *sender, uint32_t arg3,
                                    uint32_t arg4, uint32_t arg5)
{
    if (ie == NULL)
        return null_argument(0x19ef);
    if (sender == NULL)
        return null_argument(0x19f0);
    if (arg4 == 0)
        return null_argument(0x19f1);

    uint32_t vote_times;
    if (mode != 0) {
        vote_times = s_vote_rc_times;
        if (*(const alias_u32 *)(const void *)(g_mesh_ext_vote_state + 20) == 2u) {
            if (ie[50] == 1u)
                return UINT32_MAX;
            if (g_mesh_ie[7] != 0 &&
                esp_mesh_match_self(ie + (ie[7] == 0 ? 31 : 38)) != 0)
                return UINT32_MAX;
        }
    } else {
        vote_times = s_vote_ps_times;
    }

    if (call_memcmp(sender, s_mesh_rcandidate, 6) == 0 &&
        ie[7] != 0 && ie[50] != 1u) {
        clear_candidate();
        mesh_add_invalid_rc(s_vote_invalid_list, sender, vote_times);
        if (ie[45] == 128u)
            return UINT32_MAX;
    }

    struct competitor_scratch scratch;
    call_memset(&scratch.query, 0, sizeof scratch.query);
    unsigned type = ie[7];
    *(alias_u32 *)(void *)scratch.addr = 0;
    *(alias_u16 *)(void *)(scratch.addr + 4) = 0;

    int rssi = -120;
    if (type == 0 || (ie[30] & 2u) != 0) {
        const uint8_t *advertised = ie + (type == 0 ? 31 : 38);
        if (call_memcmp(advertised, MESH_ZERO_ADDR, 6) != 0) {
            rssi = signed_byte(advertised[6]);
            if (rssi != -120)
                call_memcpy(scratch.addr, advertised, 6);
        }
    }

    if (call_memcmp(scratch.addr, MESH_ZERO_ADDR, 6) == 0 || rssi == -120) {
        if (type == 0 && arg5 == 2u) {
            int sender_rssi = signed_byte(ie[29]);
            if (signed_byte(s_mesh_rcandidate[6]) < sender_rssi) {
                unsigned votes = (uint16_t)(read_le16(ie + 46) + 1u);
                mesh_set_root_candidate(sender, sender_rssi, 127u, votes);
            }
        }
        return 0;
    }

    esp_mesh_compute_votes(sender, ie, arg3, arg4);

    scratch.query.ie = scratch.expiry_ie;
    scratch.expiry_ie[45] = ie[45];
    set_lookup_addr(&scratch.query, scratch.addr);

    int expired = esp_mesh_ap_list_find_expire(s_vote_expire_list,
                                               &scratch.query) != 0;
    int rejected = expired;
    if (!expired) {
        set_lookup_addr(&scratch.query, scratch.addr);
        scratch.query.ie = NULL;
        rejected = esp_mesh_ap_list_find_invalid(3u, s_vote_invalid_list,
                                                  &scratch.query,
                                                  vote_times) != 0;
    }

    if (rejected) {
        if (call_memcmp(s_mesh_rcandidate, scratch.addr, 6) == 0) {
            uint32_t level = g_log_level;
            clear_candidate();
            log_clear_candidate(level, expired, scratch.addr, sender, ie);
        }
        return UINT32_MAX;
    }

    int was_last = call_memcmp(scratch.addr, s_mesh_last_rcandidate + 2, 6);
    unsigned ttl = ie[45];
    if (was_last == 0 && s_mesh_last_rcandidate[9] >= ttl)
        return UINT32_MAX;

    if (((ttl - 1u) & 0x80u) != 0 &&
        call_memcmp(sender, ie + (mode != 0 ? 38 : 31), 6) == 0)
        ie[45] = 128u;

    ttl = ie[45];
    if (ttl == 128u)
        rssi = signed_byte(ie[29]);

    if (call_memcmp(s_mesh_rcandidate, scratch.addr, 6) == 0) {
        mesh_process_same_root_candidate(scratch.addr, rssi, ttl,
                                         read_le16(ie + 46));
    } else {
        int current_rssi = signed_byte(s_mesh_rcandidate[6]);
        if (current_rssi < rssi ||
            (current_rssi == rssi &&
             read_le16(s_mesh_rcandidate + 8) < read_le16(ie + 46))) {
            mesh_set_root_candidate(scratch.addr, rssi, ttl,
                                    read_le16(ie + 46));
        }
    }

    return 0;
}
