/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t s_mesh_parent_candidate[184];
extern uint8_t s_parent_monitor_weak_time[8];
extern uint8_t s_parent_monitor_assoc_time[8];
extern uint8_t g_mesh_cfg_switch_parent[20];
extern uint32_t g_mesh_topology;
extern void **g_osi_funcs_p;

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_mesh_event_post(uint32_t, void *, size_t);

/* Keep the library calls even when the copy or fill size is constant. */
extern void *mesh_call_memset(void *, int, size_t) __asm__("memset");
extern void *mesh_call_memcpy(void *, const void *, size_t) __asm__("memcpy");

static const char clear_info[] =
    "%d<clear>parent candidate %02x:%02x:%02x:%02x:%02x:%02x, "
    "layer:(max:%d)%d/o:%d, assoc:(max:%d)/%d/o:%d, "
    "rssi:%d(threshold:%d), duration:%dsecs(%llusecs)";

static const char clear_warning[] =
    "%d<clear>parent candidate %02x:%02x:%02x:%02x:%02x:%02x, "
    "candidate_set:%d, %srssi:%d(threshold:%d), duration:%llusecs";

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

static uint64_t load_le64(const uint8_t *p)
{
    return load_le32(p) | ((uint64_t)load_le32(p + 4) << 32);
}

static void store_le64(uint8_t *p, uint64_t value)
{
    for (unsigned i = 0; i < 8; ++i) {
        p[i] = (uint8_t)value;
        value >>= 8;
    }
}

static uint64_t mesh_clock(void)
{
    typedef uint64_t (*clock_fn)(void);
    return ((clock_fn)g_osi_funcs_p[66])();
}

static uint64_t candidate_elapsed(const uint8_t *candidate)
{
    uint64_t first = mesh_clock();
    int earlier = (int64_t)first < (int64_t)load_le64(candidate + 160);
    uint64_t now = mesh_clock();
    uint64_t start = load_le64(candidate + 160);

    if (!earlier)
        return now - start;

    /* This branch complements only the low word before adding. */
    return now + ((start & UINT64_C(0xffffffff00000000)) |
                  (uint64_t)(uint32_t)~(uint32_t)start) + UINT64_C(1);
}

static unsigned long long candidate_duration(const uint8_t *candidate)
{
    return (unsigned long long)((int64_t)load_le64(candidate + 168) >> 20);
}

uint32_t mesh_post_parent_switch_candidate(void *arg0, void *arg1,
                                          uint32_t flags)
{
    uint8_t event[47];
    void *initialized = mesh_call_memset(event, 0, sizeof event);
    if (arg0 == NULL)
        return (uint32_t)(uintptr_t)initialized;

    const uint8_t *input = arg0;
    uint8_t *candidate = s_mesh_parent_candidate;
    int32_t rssi = (int32_t)(uintptr_t)arg1;
    uint32_t layer;
    uint32_t layer_span;

    if (load_le64(candidate + 160) == 0)
        store_le64(candidate + 160, mesh_clock());
    store_le64(s_parent_monitor_weak_time, mesh_clock());
    store_le64(s_parent_monitor_assoc_time, mesh_clock());

    uint32_t topology = g_mesh_topology;
    if (topology == 0) {
        layer = input[15];
        layer_span = input[14];
    } else {
        layer = load_le16(input + 60);
        layer_span = load_le16(input + 58);
    }

    if (!(flags & 2u) && layer_span != 0 && input[16] != input[17] &&
        (topology ? load_le16(candidate + 156) : candidate[111]) >= layer &&
        (unsigned)candidate[113] + 1u >= input[17]) {
        uint64_t elapsed = candidate_elapsed(candidate);
        if ((int64_t)elapsed < (int64_t)load_le64(candidate + 168))
            return (uint32_t)(elapsed >> 32);

        if (rssi >= (int32_t)load_le32(g_mesh_cfg_switch_parent + 12)) {
            event[0] = (uint8_t)layer;
            event[1] = (uint8_t)(layer >> 8);
            event[2] = (uint8_t)rssi;
            event[3] = input[17];
            event[5] = 1;
            mesh_call_memcpy(event + 9, candidate + 4, 6);
            mesh_call_memcpy(event + 15, candidate + 10, 32);
        } else {
            event[5] = 0;
        }

        wifi_mesh_event_post(64, event, sizeof event);
        wifi_log(1, 32, 2, clear_warning, 0x1481,
                 (unsigned)candidate[4], (unsigned)candidate[5],
                 (unsigned)candidate[6], (unsigned)candidate[7],
                 (unsigned)candidate[8], (unsigned)candidate[9],
                 (int)event[5], "<post>", (int)rssi,
                 (int32_t)load_le32(g_mesh_cfg_switch_parent + 12),
                 candidate_duration(candidate));
    } else {
        event[5] = 0;
        wifi_mesh_event_post(64, event, sizeof event);
        uint64_t elapsed = candidate_elapsed(candidate);
        uint32_t old_layer = g_mesh_topology
            ? load_le16(candidate + 156) : candidate[111];

        wifi_log(1, 32, 3, clear_info, 0x1461,
                 (unsigned)candidate[4], (unsigned)candidate[5],
                 (unsigned)candidate[6], (unsigned)candidate[7],
                 (unsigned)candidate[8], (unsigned)candidate[9],
                 (int)(layer_span + layer), (int)layer, (int)old_layer,
                 (int)input[16], (int)input[17], (int)candidate[113],
                 (int)rssi, (int32_t)load_le32(g_mesh_cfg_switch_parent + 12),
                 (int32_t)(uint32_t)(elapsed >> 20),
                 candidate_duration(candidate));
    }

    return (uint32_t)(uintptr_t)mesh_call_memset(candidate, 0, 184);
}
