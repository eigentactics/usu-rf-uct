/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_parent_candidate[184];
extern uint8_t mesh_w51_candidate_rssi_4;
extern uint8_t esp_mesh_appie[64];
extern void **g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_mesh_event_post(uint32_t, const void *, size_t);
extern void ieee80211_mesh_quick_get(const void *, uint32_t, void *);
extern void mesh_post_parent_switch_candidate(const void *, int32_t, uint32_t);

/* Keep these as library calls even when compiling with builtins enabled. */
extern void *mesh_lib_memset(void *, int, size_t) __asm__("memset");
extern int mesh_lib_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint32_t alias_word_t __attribute__((__may_alias__));
typedef uint64_t (*mesh_clock_fn)(void);

static inline uint32_t load_word(const void *p)
{
    return *(const alias_word_t *)p;
}

static inline void store_word(void *p, uint32_t value)
{
    *(alias_word_t *)p = value;
}

static inline uint64_t join_words(uint32_t lo, uint32_t hi)
{
    return ((uint64_t)hi << 32) | lo;
}

static inline uint64_t read_clock(void)
{
    return ((mesh_clock_fn)g_osi_funcs_p[66])();
}

static uint64_t candidate_elapsed(const uint8_t *candidate)
{
    uint64_t first = read_clock();
    uint32_t first_hi = (uint32_t)(first >> 32);
    uint32_t start_hi = load_word(candidate + 180);
    int before = (int32_t)first_hi < (int32_t)start_hi;

    if (first_hi == start_hi)
        before = (uint32_t)first < load_word(candidate + 176);

    uint64_t now = read_clock();
    uint32_t start_lo = load_word(candidate + 176);
    start_hi = load_word(candidate + 180);

    if (before)
        return now + join_words(~start_lo, start_hi) + UINT64_C(1);

    return now - join_words(start_lo, start_hi);
}

static int64_t candidate_duration(const uint8_t *candidate)
{
    uint32_t hi = load_word(candidate + 172);
    uint32_t lo = load_word(candidate + 168);
    return (int64_t)join_words(lo, hi);
}

/* The machine code consumes a0, a1 and a2 despite the supplied void prototype. */
uint32_t mesh_monitor_parent_candidate_ie_impl(const uint8_t *bssid,
                                              const void *parent_ie,
                                              int32_t rssi)
    __asm__("esp_mesh_monitor_parent_candidate_ie");

uint32_t mesh_monitor_parent_candidate_ie_impl(const uint8_t *bssid,
                                              const void *parent_ie,
                                              int32_t rssi)
{
    uint8_t *candidate = s_mesh_parent_candidate;
    uint8_t scratch[47];

    if (candidate[0] == 0 || parent_ie == NULL || bssid == NULL)
        return UINT32_MAX;

    int64_t elapsed = (int64_t)candidate_elapsed(candidate);
    if (elapsed >= (candidate_duration(candidate) >> 1)) {
        mesh_lib_memset(scratch, 0, sizeof scratch);
        wifi_mesh_event_post(64, scratch, sizeof scratch);

        uint64_t log_elapsed = candidate_elapsed(candidate);
        unsigned long long log_duration =
            (unsigned long long)(candidate_duration(candidate) >> 21);

        wifi_log(1, 32, 2,
                 "%d<clear>parent candidate %02x:%02x:%02x:%02x:%02x:%02x, "
                 "not receive candidate beacon within duration:%dsecs(%llusecs)",
                 0x14ff,
                 (unsigned)candidate[4], (unsigned)candidate[5],
                 (unsigned)candidate[6], (unsigned)candidate[7],
                 (unsigned)candidate[8], (unsigned)candidate[9],
                 (int32_t)(log_elapsed >> 20), log_duration);

        mesh_lib_memset(candidate, 0, 184);
        return UINT32_MAX;
    }

    uint64_t stamp = read_clock();
    store_word(candidate + 176, (uint32_t)stamp);
    store_word(candidate + 180, (uint32_t)(stamp >> 32));

    if (mesh_lib_memcmp(bssid, candidate + 4, 6) != 0)
        return UINT32_MAX;

    int32_t previous = (int8_t)mesh_w51_candidate_rssi_4;
    if (previous != -120 && previous != 0) {
        uint32_t sum = (uint32_t)(13 * previous)
                     + UINT32_C(3) * (uint32_t)rssi;
        rssi = (int32_t)sum / 16;
    }
    rssi = (int8_t)(uint8_t)rssi;

    uintptr_t appie = (uintptr_t)load_word(esp_mesh_appie);
    mesh_w51_candidate_rssi_4 = (uint8_t)rssi;
    scratch[0] = 0;
    ieee80211_mesh_quick_get((const void *)(appie + 2), 14, scratch);
    mesh_post_parent_switch_candidate(parent_ie, rssi, scratch[0]);
    return 0;
}
