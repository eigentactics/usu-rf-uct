/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t mesh_multi_recv_ack[240];
extern uint32_t g_log_level;
extern void **g_osi_funcs_p;
extern void mesh_free(void *, const char *, int);

typedef uint64_t (*mesh_clock_fn)(void);
typedef uint32_t (*mesh_log_clock_fn)(void);
typedef void (*mesh_log_fn)(unsigned, const char *, const char *, ...);

static const char mesh_tag[] = "mesh";

static const char mismatch_format[] =
    "I (%d) %s: <routing table>cidx:%d is using by "
    "%02x:%02x:%02x:%02x:%02x:%02x, discard outstanding multi-ack for "
    "%02x:%02x:%02x:%02x:%02x:%02x(pidx:%d, sub_child_cnt:%d)\n";

static const char expired_format[] =
    "I (%d) %s: <routing table>expired(%llums), wait for more ack from "
    "%02x:%02x:%02x:%02x:%02x:%02x(cidx:%d), "
    "discard(pidx:%d, sub_child_cnt:%d)\n";

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static int load_le16(const uint8_t *p)
{
    return (int)p[0] | ((int)p[1] << 8);
}

static uint64_t read_mesh_clock(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[66])();
}

static uint64_t ack_elapsed(const uint8_t *entry)
{
    uint64_t first = read_mesh_clock();
    uint32_t first_hi = (uint32_t)(first >> 32);
    uint32_t saved_hi = load_le32(entry + 20);
    int earlier = (first_hi ^ UINT32_C(0x80000000)) <
                  (saved_hi ^ UINT32_C(0x80000000));

    if (first_hi == saved_hi)
        earlier = (uint32_t)first < load_le32(entry + 16);

    uint64_t now = read_mesh_clock();
    uint32_t lo = load_le32(entry + 16);
    uint32_t hi = load_le32(entry + 20);
    uint64_t delta;

    if (earlier) {
        /* This branch complements only the low word in the original. */
        delta = now + (((uint64_t)hi << 32) | (uint32_t)~lo) + 1;
    } else {
        delta = now - (((uint64_t)hi << 32) | lo);
    }

    /* RV32's two-word arithmetic right shift by 10. */
    return (delta >> 10) |
           ((delta >> 63) ? (UINT64_MAX << 54) : UINT64_C(0));
}

uint32_t esp_mesh_check_multi_redundant_ack(void *index_arg, void *addr_arg,
                                          uint32_t unused2, uint32_t unused3)
{
    uint32_t index = (uint32_t)(uintptr_t)index_arg;
    uint8_t *entry = mesh_multi_recv_ack + index * UINT32_C(24);
    const uint8_t *addr = addr_arg;
    uint32_t flags = load_le32(entry + 4);
    int free_line;

    (void)unused2;
    (void)unused3;

    if ((flags & UINT32_C(0x007f0000)) == 0 ||
        (flags & UINT32_C(0x00800000)) == 0)
        return 0;

    /* Keep these as external calls even when compiling with builtins. */
    int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;

    if (compare_bytes(entry, addr, 6) != 0) {
        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    uint32_t stamp = ((mesh_log_clock_fn)osi[85])();
                    log(3, mesh_tag, mismatch_format, (int)stamp, mesh_tag,
                        (int)index,
                        (unsigned)addr[0], (unsigned)addr[1],
                        (unsigned)addr[2], (unsigned)addr[3],
                        (unsigned)addr[4], (unsigned)addr[5],
                        (unsigned)entry[0], (unsigned)entry[1],
                        (unsigned)entry[2], (unsigned)entry[3],
                        (unsigned)entry[4], (unsigned)entry[5],
                        entry[6] & 127, load_le16(entry + 12));
                }
            }
        }
        free_line = 1489;
    } else {
        uint64_t elapsed = ack_elapsed(entry);

        if ((elapsed >> 63) != 0 || elapsed <= UINT64_C(5000))
            return 0;

        if (g_log_level > 2) {
            void **osi = g_osi_funcs_p;
            if (osi != NULL) {
                mesh_log_fn log = (mesh_log_fn)osi[83];
                if (log != NULL) {
                    uint32_t stamp = ((mesh_log_clock_fn)osi[85])();
                    uint64_t logged_elapsed = ack_elapsed(entry);
                    log(3, mesh_tag, expired_format, (int)stamp, mesh_tag,
                        (unsigned long long)logged_elapsed,
                        (unsigned)addr[0], (unsigned)addr[1],
                        (unsigned)addr[2], (unsigned)addr[3],
                        (unsigned)addr[4], (unsigned)addr[5],
                        (int)index, entry[6] & 127, load_le16(entry + 12));
                }
            }
        }
        free_line = 1502;
    }

    mesh_free((void *)(uintptr_t)load_le32(entry + 8), __func__, free_line);
    void *(*volatile clear_bytes)(void *, int, size_t) = memset;
    clear_bytes(entry, 0, 24);
    return 0;
}
