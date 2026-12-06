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
                             uint32_t size)
{
    return ((unpack_field_fn)r_ip_funcs_p[41])(src, dst, src_end, dst_end, size);
}

uint32_t hci_le_set_ext_adv_en_cmd_upk(uint32_t output, uint32_t input,
                                      uint32_t output_length, uint32_t input_length)
{
    uint16_t *length = (uint16_t *)(uintptr_t)output_length;
    if (input == 0) {
        *length = 42;
        return 0;
    }

    _Alignas(uint32_t) uint8_t scratch[42];
    uint8_t *base;
    uint8_t *dst_end;
    if (output != 0) {
        base = (uint8_t *)(uintptr_t)output;
        dst_end = (uint8_t *)((uintptr_t)base + *length);
    } else {
        base = scratch;
        dst_end = scratch + sizeof scratch;
    }

    const uint8_t *src = (const uint8_t *)(uintptr_t)input;
    const uint8_t *src_end = (const uint8_t *)((uintptr_t)input + input_length);
    uint8_t *dst = base;
    uint32_t status = unpack_field(&src, &dst, src_end, dst_end, 1);
    if (status != 0)
        goto done;

    dst = base + 1;
    status = unpack_field(&src, &dst, src_end, dst_end, 1);
    if (status != 0)
        goto done;

    if (base[1] > 63)
        ((assert_fn)r_plf_funcs_p[2])(0, "hci_msg.c", 2464);

    if (output == 0)
        dst_end = (uint8_t *)0;

    for (uint32_t i = 0; i < base[1]; ++i) {
        dst = (uint8_t *)((uintptr_t)base + 2 + i);
        status = unpack_field(&src, &dst, src_end, dst_end, 1);
        if (status != 0)
            break;

        dst = (uint8_t *)((uintptr_t)base + 12 + 2 * i);
        status = unpack_field(&src, &dst, src_end, dst_end, 2);
        if (status != 0)
            break;

        dst = (uint8_t *)((uintptr_t)base + 32 + i);
        status = unpack_field(&src, &dst, src_end, dst_end, 1);
        if (status != 0)
            break;
    }

done:
    *length = (uint16_t)((uintptr_t)dst - (uintptr_t)base);
    return status;
}
