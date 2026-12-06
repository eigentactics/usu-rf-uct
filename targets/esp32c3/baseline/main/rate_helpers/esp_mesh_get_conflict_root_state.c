/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>

extern uint32_t s_mesh_conflict_roots;
extern void **g_osi_funcs_p;
extern int mesh_root_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

static uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static uint32_t load_le32(const uint8_t *p)
{
    return load_le16(p) | (load_le16(p + 2) << 16);
}

static uint64_t read_clock(void)
{
    typedef int64_t (*clock_fn)(void);
    return (uint64_t)((clock_fn)g_osi_funcs_p[66])();
}

uint32_t esp_mesh_get_conflict_root_state(uint32_t input_addr,
                                         uint32_t index_addr,
                                         uint32_t unused,
                                         uint32_t enabled)
{
    (void)unused;

    if (input_addr == 0 || enabled == 0)
        return 2;

    uint8_t *const roots = (uint8_t *)(uintptr_t)s_mesh_conflict_roots;
    if (roots == NULL)
        return 2;

    const uint8_t *const input = (const uint8_t *)(uintptr_t)input_addr;

    for (uint32_t i = 0; i < 10; ++i) {
        uint8_t *const entry = roots + 24 * i;
        if ((entry[9] & 1u) == 0 ||
            mesh_root_memcmp(entry + 17, input + 4, 6) != 0)
            continue;

        uint64_t now = read_clock();
        uint32_t lo = load_le32(entry + 1);
        uint32_t hi = load_le32(entry + 5);
        uint32_t now_hi = (uint32_t)(now >> 32);
        const uint32_t sign = UINT32_C(0x80000000);
        int earlier = (now_hi ^ sign) < (hi ^ sign) ||
                      (now_hi == hi && (uint32_t)now < lo);

        now = read_clock();
        lo = load_le32(entry + 1);
        hi = load_le32(entry + 5);

        uint64_t elapsed;
        if (earlier) {
            /* This path complements only the stored low word. */
            elapsed = now + (((uint64_t)hi << 32) | (uint32_t)~lo) + 1;
        } else {
            elapsed = now - (((uint64_t)hi << 32) | lo);
        }

        uint32_t result = 0;
        uint32_t lifetime = load_le32(entry + 9) >> 1;
        if ((elapsed >> 63) == 0 && (elapsed >> 10) >= lifetime) {
            entry[9] &= 0xfeu;
            roots[0] = (uint8_t)(roots[0] - 1u);
            result = 1;
        }

        int32_t sample = (int8_t)input[10];
        if (sample != -127 && load_le16(input) >= load_le16(entry + 13)) {
            int32_t reference = (int8_t)entry[23];
            if (reference != 0)
                sample = (13 * reference + 3 * sample) / 16;

            int32_t field_delta = (int32_t)load_le16(input + 2) -
                                  (int32_t)load_le16(entry + 15);
            int32_t sample_delta = sample - reference;
            if (field_delta < -1 || field_delta > 1 ||
                sample_delta < -1 || sample_delta > 1)
                result = 3;
        }

        if (index_addr != 0)
            *(uint32_t *)(uintptr_t)index_addr = i;
        return result;
    }

    return 2;
}
