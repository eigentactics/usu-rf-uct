/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*unpack_field_fn)(const uint8_t **, uint8_t **,
                                    const uint8_t *, uint8_t *, uint32_t);
typedef void (*assert_fn)(uint32_t, const char *, uint32_t);

static uint32_t unpack_field(const uint8_t **src, uint8_t **dst,
                             const uint8_t *src_end, uint8_t *dst_end,
                             uint32_t width)
{
    unpack_field_fn fn = (unpack_field_fn)(uintptr_t)r_ip_funcs_p[41];
    return fn(src, dst, src_end, dst_end, width);
}

uint32_t hci_le_set_ext_scan_param_cmd_upk(uint32_t out_addr,
                                          uint32_t in_addr,
                                          uint32_t len_addr,
                                          uint32_t in_len)
{
    uint16_t *out_len = (uint16_t *)(uintptr_t)len_addr;
    _Alignas(16) uint8_t scratch[16];

    if (in_addr == 0) {
        *out_len = 16;
        return 0;
    }

    uint8_t *base;
    uint8_t *dst_end;
    if (out_addr != 0) {
        base = (uint8_t *)(uintptr_t)out_addr;
        dst_end = (uint8_t *)((uintptr_t)out_addr + *out_len);
    } else {
        base = scratch;
        dst_end = scratch + sizeof scratch;
    }

    const uint8_t *src = (const uint8_t *)(uintptr_t)in_addr;
    const uint8_t *src_end = (const uint8_t *)((uintptr_t)in_addr + in_len);
    uint8_t *dst;
    uint32_t status;

    for (unsigned i = 0; i < 3; ++i) {
        dst = base + i;
        status = unpack_field(&src, &dst, src_end, dst_end, 1);
        if (status != 0)
            goto done;
    }

    unsigned count = 0;
    for (unsigned phys = base[2]; phys != 0; phys >>= 1)
        count += phys & 1u;

    if (count > 2) {
        assert_fn report = (assert_fn)(uintptr_t)r_plf_funcs_p[2];
        report(0, "hci_msg.c", 1817);
    }

    if (out_addr == 0)
        dst_end = 0;

    for (unsigned i = 0; i < count; ++i) {
        uintptr_t record = (uintptr_t)base + 4u + 6u * i;

        dst = (uint8_t *)record;
        status = unpack_field(&src, &dst, src_end, dst_end, 1);
        if (status != 0)
            goto done;

        dst = (uint8_t *)(record + 2u);
        status = unpack_field(&src, &dst, src_end, dst_end, 2);
        if (status != 0)
            goto done;

        dst = (uint8_t *)(record + 4u);
        status = unpack_field(&src, &dst, src_end, dst_end, 2);
        if (status != 0)
            goto done;
    }
    status = 0;

done:
    *out_len = (uint16_t)((uintptr_t)dst - (uintptr_t)base);
    return status;
}
