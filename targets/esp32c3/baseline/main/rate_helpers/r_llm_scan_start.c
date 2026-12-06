/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void *p_llm_env;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le16(uint8_t *p, uint16_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    store_le16(p, (uint16_t)value);
    store_le16(p + 2, (uint16_t)(value >> 16));
}

uint32_t r_llm_scan_start(uint32_t activity_id, uint32_t arg)
{
    typedef uint32_t (*start_fn)(uint32_t, void *);
    typedef uint32_t (*failure_fn)(uint32_t, const char *, uint32_t);
    typedef void (*address_error_fn)(uint32_t, uint32_t, const char *,
                                     uint32_t);

    const uint8_t *env = p_llm_env;
    const uint8_t *activity =
        (const uint8_t *)((uintptr_t)load_le32(env + 8) + activity_id * 68u);
    const uint8_t *cfg = (const uint8_t *)(uintptr_t)load_le32(activity);
    _Alignas(8) uint8_t params[24];
    uint8_t phys = cfg[2];

    /* Leave the absent PHY's interval and scan type untouched. */
    store_le32(params + 12, 0);
    params[7] = phys;

    if (phys & 1u) {
        params[16] = cfg[4];
        store_le16(params + 8, load_le16(cfg + 6));
        store_le16(params + 12, load_le16(cfg + 8));
    }

    if (phys & 4u) {
        const uint8_t *coded = cfg + ((phys & 1u) ? 6u : 0u);
        params[17] = coded[4];
        store_le16(params + 10, load_le16(coded + 6));
        store_le16(params + 14, load_le16(coded + 8));
    }

    if (phys == 5u) {
        uint32_t window_sum =
            (uint32_t)load_le16(params + 12) + load_le16(params + 14);

        if (load_le16(params + 8) < window_sum)
            store_le16(params + 8, (uint16_t)window_sum);
        if (load_le16(params + 10) < window_sum)
            store_le16(params + 10, (uint16_t)window_sum);
    }

    uint8_t address_type = cfg[0];
    params[18] = address_type;
    params[6] = (uint8_t)arg;
    params[19] = cfg[1];
    store_le16(params + 22, load_le16(activity + 40));
    params[20] = env[198];

    switch (address_type) {
    case 0:
    case 2:
        store_le32(params, load_le32(env + 12));
        store_le16(params + 4, load_le16(env + 16));
        break;
    case 1:
    case 3: {
        /* Preserve the call rather than inlining the six-byte copy. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy(params, env + 18, 6);
        break;
    }
    default:
        ((address_error_fn)r_plf_funcs_p[3])(address_type, 0, "llm_scan.c", 0x945u);
        break;
    }

    uint32_t result = ((start_fn)r_ip_funcs_p[270])(activity_id, params);
    if (result != 0)
        return ((failure_fn)r_plf_funcs_p[2])(0, "llm_scan.c", 0x94du);
    return result;
}
