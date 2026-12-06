/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_mesh_last_rcandidate[12];
extern uint32_t s_vote_rc_times;
extern uint32_t s_vote_ps_times;
extern void **g_osi_funcs_p;

extern uint32_t mesh_is_last_rc_existing(void *, void *, uint32_t);
extern uint32_t esp_mesh_ap_list_find_invalid(uint32_t, uint32_t, void *,
                                             uint32_t);

/* Keep these as external calls rather than compiler built-ins. */
extern int rc_memcmp(const void *, const void *, size_t) __asm__("memcmp");
extern void *rc_memset(void *, int, size_t) __asm__("memset");
extern void *rc_memcpy(void *, const void *, size_t) __asm__("memcpy");

typedef void (*rc_log_fn)(unsigned, const char *, const char *, ...);
typedef uint32_t (*rc_timestamp_fn)(void);

static const char mesh_tag[] = "mesh";
static const char mesh_file[] = "mesh_parent.c";

static void rc_clear_candidate(void)
{
    s_mesh_rcandidate[4] = 0;
    s_mesh_rcandidate[5] = 0;
    s_mesh_rcandidate[6] = 0;
    s_mesh_rcandidate[7] = 0;
    s_mesh_rcandidate[0] = 0;
    s_mesh_rcandidate[1] = 0;
    s_mesh_rcandidate[2] = 0;
    s_mesh_rcandidate[3] = 0;
    s_mesh_rcandidate[6] = 0x88;
    s_mesh_rcandidate[8] = 0;
    s_mesh_rcandidate[9] = 0;
}

static void rc_log_clear(int line, const char *reason)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        rc_log_fn log = (rc_log_fn)osi[83];
        int timestamp = (int)((rc_timestamp_fn)osi[85])();
        log(2, mesh_tag,
            "W (%d) %s: [%s,%d] %d, %s, clear s_mesh_rcandidate\n",
            timestamp, mesh_tag, mesh_file, line, line, reason);
    }
}

static void rc_log_negative(const uint8_t *candidate)
{
    void **osi = g_osi_funcs_p;
    if (osi != NULL && osi[83] != NULL) {
        rc_log_fn log = (rc_log_fn)osi[83];
        int timestamp = (int)((rc_timestamp_fn)osi[85])();
        int total = candidate[10] | ((int)candidate[11] << 8);

        log(1, mesh_tag,
            "E (%d) %s: [%s,%d] rc[%d/%d]"
            "[%02x:%02x:%02x:%02x:%02x:%02x,%d]\n",
            timestamp, mesh_tag, mesh_file, 0x1b33,
            (int)candidate[9], total,
            (unsigned)candidate[2], (unsigned)candidate[3],
            (unsigned)candidate[4], (unsigned)candidate[5],
            (unsigned)candidate[6], (unsigned)candidate[7],
            (int)(int8_t)candidate[8]);
    }

    if (((uint8_t)(candidate[9] - 1) & 0x80u) != 0) {
        osi = g_osi_funcs_p;
        if (osi != NULL && osi[83] != NULL) {
            rc_log_fn log = (rc_log_fn)osi[83];
            int timestamp = (int)((rc_timestamp_fn)osi[85])();
            log(1, mesh_tag, "E (%d) %s: [%s,%d] pandora\n\n",
                timestamp, mesh_tag, mesh_file, 0x1b35);
        }
    }
}

uint32_t mesh_check_last_rcandidate(void *context, void *record,
                                   uint32_t second_key, uint32_t first_key,
                                   uint32_t invalid_key)
{
    uint8_t *candidate = record;
    uint8_t *address = candidate + 2;
    _Alignas(4) uint8_t scratch[108];

    if (rc_memcmp(address, MESH_ZERO_ADDR, 6) == 0 ||
        candidate[8] == 0x88)
        return 0;

    rc_memset(scratch, 0, sizeof scratch);
    uint32_t vote_times = context != NULL ? s_vote_rc_times : s_vote_ps_times;
    uint8_t status = candidate[9];

    if (status == 0x80) {
        s_mesh_last_rcandidate[0] |= 1u;
        return 0;
    }

    if ((status & 0x80u) != 0) {
        rc_log_negative(candidate);
        return 0;
    }

    uint32_t first = mesh_is_last_rc_existing(context, record, first_key);
    if (first == 1) {
        s_mesh_last_rcandidate[0] |= 2u;
        return 0;
    }

    uint32_t second = mesh_is_last_rc_existing(context, record, second_key);
    if (second == 3) {
        rc_log_clear(0x1b22, "last rc becomes invalid");
        rc_clear_candidate();
        s_mesh_last_rcandidate[0] |= 8u;
    } else if (second == 1) {
        s_mesh_last_rcandidate[0] |= 2u;
    } else if (first == 4 && second == 4) {
        rc_memcpy(scratch, address, 6);
        if (esp_mesh_ap_list_find_invalid(3, invalid_key, scratch,
                                          vote_times) != 0) {
            rc_log_clear(0x1b2d, "last rc is not found");
            rc_clear_candidate();
            s_mesh_last_rcandidate[0] |= 16u;
        }
    }

    return 0;
}
