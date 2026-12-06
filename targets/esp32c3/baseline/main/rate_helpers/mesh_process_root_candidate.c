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
extern uint8_t MESH_ZERO_ADDR[6];
extern uint8_t s_mesh_rcandidate[10];
extern uint8_t s_mesh_last_rcandidate[12];

extern void mesh_check_rc_expire(uint32_t, uint8_t *, uint8_t *);
extern void esp_mesh_compute_votes(uint32_t, uint8_t *, uint32_t, uint32_t);
extern uint32_t esp_mesh_match_self(const uint8_t *);
extern void mesh_set_root_candidate(uint8_t *, int32_t, uint32_t, uint32_t);
extern void mesh_set_root_candidate_ie(uint32_t, uint32_t, uint32_t, uint32_t);
extern void set_mesh_ie(void) __asm__("esp_mesh_set_ie.constprop.0.isra.0");

/* Keep these as external calls even when the length is constant. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");
extern int compare_bytes(const void *, const void *, size_t) __asm__("memcmp");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

static void reset_root_candidate(void)
{
    *(volatile alias_u32 *)(void *)(s_mesh_rcandidate + 4) = 0;
    *(volatile alias_u32 *)(void *)(s_mesh_rcandidate + 0) = 0;
    *(volatile alias_u16 *)(void *)(s_mesh_rcandidate + 8) = 0;
    ((volatile uint8_t *)s_mesh_rcandidate)[6] = 0x88;
}

static uint32_t read_ie_le16(unsigned offset)
{
    return (uint32_t)g_mesh_ie[offset] |
           ((uint32_t)g_mesh_ie[offset + 1] << 8);
}

static void write_ie_le16(unsigned offset, uint32_t value)
{
    g_mesh_ie[offset] = (uint8_t)value;
    g_mesh_ie[offset + 1] = (uint8_t)(value >> 8);
}

uint32_t mesh_process_root_candidate(uint32_t mode, uint32_t votes_arg,
                                     uint32_t context)
{
    _Alignas(4) uint8_t addr[6];
    unsigned addr_offset;
    int32_t rssi;
    uint8_t count;

    if (context == 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;

            if (osi != NULL) {
                log_write_fn log_write = (log_write_fn)osi[83];

                if (log_write != NULL) {
                    static const char tag[] = "mesh";
                    static const char format[] = "I (%d) %s: %s %u null args\n";
                    static const char file[] = "mesh_parent.c";
                    uint32_t timestamp = ((log_timestamp_fn)osi[85])();

                    log_write(3, tag, format, (int32_t)timestamp, tag, file, 868u);
                }
            }
        }
        return 0x4008u;
    }

    addr_offset = mode != 0 ? 38u : 31u;
    copy_bytes(addr, g_mesh_ie + addr_offset, sizeof addr);
    rssi = (int8_t)g_mesh_ie[addr_offset + sizeof addr];

    count = g_mesh_ie[45];
    if (count >= 1u && count <= 128u &&
        compare_bytes(addr, MESH_ZERO_ADDR, sizeof addr) != 0 &&
        rssi != -120) {
        mesh_check_rc_expire(mode, addr, g_mesh_ie);
    } else if (g_is_root_fixed == 0) {
        reset_root_candidate();
        mesh_set_root_candidate_ie(0, 0, 0, mode);
        write_ie_le16(46, 0);
        write_ie_le16(48, 0);
        g_mesh_ie[45] = 0;
    }

    copy_bytes(addr, g_mesh_ie + addr_offset, sizeof addr);
    rssi = (int8_t)g_mesh_ie[addr_offset + sizeof addr];

    if (compare_bytes(addr, MESH_ZERO_ADDR, sizeof addr) != 0 &&
        rssi != -120) {
        uint32_t votes = 0;
        uint32_t candidate_votes;

        esp_mesh_compute_votes(0, g_mesh_ie, votes_arg, context);
        if (votes_arg != 0)
            votes = *(const alias_u16 *)(uintptr_t)votes_arg;
        write_ie_le16(48, votes);

        if (esp_mesh_match_self(addr) != 0)
            candidate_votes = read_ie_le16(48);
        else
            candidate_votes = *(const alias_u16 *)(const void *)(s_mesh_rcandidate + 8);

        count = g_mesh_ie[45];
        reset_root_candidate();
        mesh_set_root_candidate(addr, rssi, count, candidate_votes);
        write_ie_le16(46, candidate_votes);
    }

    set_mesh_ie();
    copy_bytes(s_mesh_last_rcandidate + 2, addr, sizeof addr);
    s_mesh_last_rcandidate[9] = g_mesh_ie[45];
    *(alias_u16 *)(void *)(s_mesh_last_rcandidate + 10) =
        (uint16_t)read_ie_le16(46);
    s_mesh_last_rcandidate[0] &= 0xe8u;
    return 0;
}
