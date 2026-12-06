/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*copy_field_fn)(const uint8_t **, uint8_t **,
                                  const uint8_t *, uint8_t *, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t unpack_field(const uint8_t **src, uint8_t **dst,
                             const uint8_t *src_end, uint8_t *dst_end,
                             uint32_t width)
{
    return ((copy_field_fn)r_ip_funcs_p[41])(src, dst, src_end, dst_end,
                                           width);
}

uint32_t hci_le_ext_create_con_cmd_upk(uint32_t out_addr, uint32_t in_addr,
                                      uint32_t size_addr, uint32_t in_len)
{
    uint16_t *out_size = (uint16_t *)(uintptr_t)size_addr;
    _Alignas(4) uint8_t scratch[58];
    uint8_t *base;
    uint8_t *dst_end;
    uint8_t *dst;
    const uint8_t *src;
    const uint8_t *src_end;
    uint32_t status;
    unsigned phy_count = 0;
    static const uint8_t offsets[] = {0, 1, 2, 3, 9};
    static const uint8_t widths[] = {1, 1, 1, 6, 1};

    if (in_addr == 0) {
        *out_size = 58;
        return 0;
    }

    if (out_addr != 0) {
        base = (uint8_t *)(uintptr_t)out_addr;
        dst_end = (uint8_t *)((uintptr_t)base + *out_size);
    } else {
        base = scratch;
        dst_end = scratch + sizeof scratch;
    }

    src = (const uint8_t *)(uintptr_t)in_addr;
    src_end = (const uint8_t *)((uintptr_t)src + in_len);

    for (unsigned i = 0; i < sizeof offsets; ++i) {
        dst = (uint8_t *)((uintptr_t)base + offsets[i]);
        status = unpack_field(&src, &dst, src_end, dst_end, widths[i]);
        if (status != 0)
            goto done;
    }

    for (unsigned phys = base[9]; phys != 0; phys >>= 1)
        phy_count += phys & 1u;

    if (phy_count > 3)
        ((assert_fn)r_plf_funcs_p[2])(0, "hci_msg.c", 1975);

    if (out_addr == 0)
        dst_end = 0;

    for (unsigned phy = 0; phy < phy_count; ++phy) {
        for (unsigned field = 0; field < 8; ++field) {
            dst = (uint8_t *)((uintptr_t)base + 10u + 16u * phy + 2u * field);
            status = unpack_field(&src, &dst, src_end, dst_end, 2);
            if (status != 0)
                goto done;
        }
    }

    status = 0;

done:
    *out_size = (uint16_t)((uintptr_t)dst - (uintptr_t)base);
    return status;
}
