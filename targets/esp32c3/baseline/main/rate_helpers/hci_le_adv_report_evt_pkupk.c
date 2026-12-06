/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*pack_bytes_fn)(uint8_t **, uint8_t **,
                                  uint8_t *, uint8_t *, uint32_t);

static inline uint32_t pack_field(uint8_t **in, uint8_t **out,
                                  uint8_t *in_end, uint8_t *out_end,
                                  uint32_t size)
{
    pack_bytes_fn pack_bytes = (pack_bytes_fn)r_ip_funcs_p[41];
    return pack_bytes(in, out, in_end, out_end, size);
}

uint32_t hci_le_adv_report_evt_pkupk(uint32_t out_addr, uint32_t in_addr,
                                    uint32_t out_len_addr, uint32_t in_len)
{
    uint16_t *out_len = (uint16_t *)(uintptr_t)out_len_addr;
    uint8_t scratch[43];
    uint8_t *out_base;
    uint8_t *out_end;
    uint32_t status = 0;

    if (in_addr == 0) {
        *out_len = 0;
        return 0;
    }

    if (out_addr == 0) {
        out_base = scratch;
        out_end = scratch + sizeof scratch;
    } else {
        out_base = (uint8_t *)(uintptr_t)out_addr;
        out_end = (uint8_t *)(uintptr_t)(out_addr + *out_len);
    }

    uint8_t *in_end = (uint8_t *)(uintptr_t)(in_addr + in_len);
    uint8_t *in_cursor = (uint8_t *)(uintptr_t)in_addr;
    uint8_t *out_cursor = out_base;

    status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
    if (status != 0)
        goto done;

    in_cursor = (uint8_t *)(uintptr_t)(in_addr + 1);
    status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
    if (status != 0)
        goto done;

    for (uint32_t i = 0, len_addr = in_addr + 10;
         i < *(const uint8_t *)(uintptr_t)(in_addr + 1);
         ++i, len_addr += 41) {
        in_cursor = (uint8_t *)(uintptr_t)(len_addr - 8);
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
        if (status != 0)
            goto done;

        in_cursor = (uint8_t *)(uintptr_t)(len_addr - 7);
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
        if (status != 0)
            goto done;

        in_cursor = (uint8_t *)(uintptr_t)(len_addr - 6);
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 6);
        if (status != 0)
            goto done;

        in_cursor = (uint8_t *)(uintptr_t)len_addr;
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
        if (status != 0)
            goto done;

        in_cursor = (uint8_t *)(uintptr_t)(len_addr + 1);
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end,
                            *(const uint8_t *)(uintptr_t)len_addr);
        if (status != 0)
            goto done;

        in_cursor = (uint8_t *)(uintptr_t)(len_addr + 32);
        status = pack_field(&in_cursor, &out_cursor, in_end, out_end, 1);
        if (status != 0)
            goto done;
    }

done:
    *out_len = (uint16_t)((uintptr_t)out_cursor - (uintptr_t)out_base);
    return status;
}
