/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern uint8_t g_is_root_fixed;
extern uint8_t g_mesh_ie[58];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_mesh_last_rcandidate[12];
extern uint8_t s_parent_map_list[8];
extern uint8_t s_parent_idle_list[8];
extern uint8_t s_vote_expire_list[8];

extern uint32_t esp_mesh_match_self(const uint8_t *);
extern void *esp_mesh_ap_list_find(void *, const void *, uint32_t);
extern void esp_mesh_ap_list_clear_expire(void *, const void *);
extern void esp_mesh_ap_enqueue(void *, const void *);
extern void mesh_set_root_candidate_ie(uint32_t, uint32_t, uint32_t, uint32_t);

/* Use non-builtin identifiers so the explicit library calls are retained. */
extern void *rc_memset(void *, int, size_t) __asm__("memset");
extern void *rc_memcpy(void *, const void *, size_t) __asm__("memcpy");
extern int rc_memcmp(const void *, const void *, size_t) __asm__("memcmp");

struct rc_entry {
    uint8_t addr[6];
    uint8_t fields[86];
    uint8_t *scratch;
    uint8_t tail[12];
};

_Static_assert(offsetof(struct rc_entry, scratch) == 92, "RV32 layout");
_Static_assert(sizeof(struct rc_entry) == 108, "RV32 layout");

typedef void (*rc_logger)(unsigned, const char *, const char *, ...);
typedef uint32_t (*rc_timestamp)(void);

enum rc_log_event {
    RC_NULL_ARGUMENT,
    RC_EXPIRED,
    RC_OLD_INVALID,
    RC_NEW_INVALID
};

static void rc_log(enum rc_log_event event, uint32_t vote, unsigned line,
                   const uint8_t *addr, const uint8_t *ie)
{
    static const char tag[] = "mesh";
    static const char file[] = "mesh_parent.c";
    void **osi;
    rc_logger log;
    uint32_t timestamp;
    const char *mode;

    if (event != RC_OLD_INVALID && g_log_level <= 2)
        return;

    osi = g_osi_funcs_p;
    if (osi == NULL || osi[83] == NULL)
        return;

    log = (rc_logger)osi[83];
    timestamp = ((rc_timestamp)osi[85])();
    mode = vote != 0 ? "[VOTE]" : "[SCAN]";

    switch (event) {
    case RC_NULL_ARGUMENT:
        log(3, tag, "I (%d) %s: %s %u null args\n",
            timestamp, tag, file, line);
        break;
    case RC_EXPIRED:
        log(3, tag,
            "I (%d) %s: %d%sthe heard rc[%02x:%02x:%02x:%02x:%02x:%02x], "
            "vote_ttl:%d <= last ttl:%d, expired\n",
            timestamp, tag, 813, mode,
            addr[0], addr[1], addr[2], addr[3], addr[4], addr[5],
            ie[45], s_mesh_last_rcandidate[9]);
        break;
    case RC_OLD_INVALID:
        log(2, tag,
            "W (%d) %s: [%s,%d] %d%sthe heard rc[%02x:%02x:%02x:%02x:%02x:%02x], "
            "ttl:%d, invalid\n",
            timestamp, tag, file, 830, 830, mode,
            addr[0], addr[1], addr[2], addr[3], addr[4], addr[5], ie[45]);
        break;
    case RC_NEW_INVALID:
        log(3, tag,
            "I (%d) %s: %d%sthe new heard rc[%02x:%02x:%02x:%02x:%02x:%02x], "
            "ttl:%d, invalid\n",
            timestamp, tag, 855, mode,
            addr[0], addr[1], addr[2], addr[3], addr[4], addr[5], ie[45]);
        break;
    }
}

/*
 * The disassembly uses a0, a1, and a2 as inputs. The supplied two-argument
 * prototype cannot supply the IE pointer in a2, so the exported symbol
 * uses the observed three-argument ABI.
 */
uint32_t mesh_check_rc_expire_entry(uint32_t vote, const uint8_t *addr,
                                    uint8_t *ie)
    __asm__("mesh_check_rc_expire");

uint32_t mesh_check_rc_expire_entry(uint32_t vote, const uint8_t *addr,
                                    uint8_t *ie)
{
    struct {
        uint8_t scratch[60];
        struct rc_entry entry;
    } local;
    uint8_t ttl;
    int same;

    if (addr == NULL || ie == NULL) {
        rc_log(RC_NULL_ARGUMENT, vote, addr == NULL ? 784u : 785u, NULL, NULL);
        return UINT32_C(0x4008);
    }

    ie[30] &= UINT8_C(0xef);
    if (esp_mesh_match_self(addr) != 0) {
        ie[45] = UINT8_C(0x80);
        return 0;
    }

    rc_memset((uint8_t *)&local.entry + 4, 0, 104);
    rc_memcpy(local.entry.addr, addr, 6);
    same = rc_memcmp(addr, s_mesh_last_rcandidate + 2, 6) == 0;

    if (same) {
        if (s_mesh_last_rcandidate[0] & 2u) {
            ie[45] = 127;
            return 0;
        }

        ttl = ie[45];
        if (ttl != 127 && ttl <= s_mesh_last_rcandidate[9]) {
            rc_log(RC_EXPIRED, vote, 0, addr, ie);
            ie[30] |= UINT8_C(0x10);
            local.entry.scratch = local.scratch;
            local.scratch[45] = s_mesh_last_rcandidate[9];
            esp_mesh_ap_enqueue(s_vote_expire_list, &local.entry);
            goto clear_candidate;
        }
    } else {
        if (esp_mesh_ap_list_find(s_parent_map_list, &local.entry, 0) != NULL ||
            esp_mesh_ap_list_find(s_parent_idle_list, &local.entry, 0) != NULL) {
            ie[45] = 127;
            esp_mesh_ap_list_clear_expire(s_vote_expire_list, &local.entry);
            return 0;
        }
        ttl = ie[45];
    }

    ie[45] = (uint8_t)(ttl - 1u);
    if (((uint8_t)(ttl - 2u) & UINT8_C(0x80)) == 0)
        return 0;

    rc_log(same ? RC_OLD_INVALID : RC_NEW_INVALID, vote, 0, addr, ie);

clear_candidate:
    if (g_is_root_fixed == 0) {
        typedef uint32_t rc_alias_word __attribute__((__may_alias__));
        typedef uint16_t rc_alias_half __attribute__((__may_alias__));
        volatile uint8_t *candidate = s_mesh_rcandidate;
        volatile uint8_t *mesh_ie = g_mesh_ie;

        *(volatile rc_alias_word *)(candidate + 4) = 0;
        *(volatile rc_alias_word *)(candidate + 0) = 0;
        *(volatile rc_alias_half *)(candidate + 8) = 0;
        candidate[6] = UINT8_C(0x88);

        mesh_set_root_candidate_ie(0, 0, 0, vote);

        mesh_ie[46] = 0;
        mesh_ie[47] = 0;
        mesh_ie[48] = 0;
        mesh_ie[49] = 0;
        mesh_ie[45] = 0;
    }
    return 0;
}
