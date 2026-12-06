/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

/* Register-level interface of the pack helper at table offset 164. */
typedef uint32_t (*pack_bytes_fn)(uint32_t *src_cursor,
                                  uint32_t *dst_cursor,
                                  uint32_t src_end,
                                  uint32_t dst_end,
                                  uint32_t count);

static uint32_t pack_bytes(uint32_t *src_cursor, uint32_t *dst_cursor,
                           uint32_t src_end, uint32_t dst_end,
                           uint32_t count)
{
    pack_bytes_fn fn = (pack_bytes_fn)r_ip_funcs_p[41];
    return fn(src_cursor, dst_cursor, src_end, dst_end, count);
}

uint32_t hci_le_ext_adv_report_evt_pkupk(uint32_t dst, uint32_t src,
                                       uint32_t dst_len_addr, uint32_t src_len)
{
    uint16_t *dst_len = (uint16_t *)(uintptr_t)dst_len_addr;
    _Alignas(16) uint8_t scratch[256];
    uint32_t dst_end;
    uint32_t src_end;
    uint32_t src_cursor;
    uint32_t dst_cursor;
    uint32_t status;
    uint32_t report;

    if (src == 0) {
        *dst_len = 0;
        return 0;
    }

    if (dst != 0) {
        dst_end = dst + *dst_len;
    } else {
        dst = (uint32_t)(uintptr_t)scratch;
        dst_end = (uint32_t)(uintptr_t)(scratch + sizeof scratch);
    }

    src_end = src + src_len;
    src_cursor = src;
    dst_cursor = dst;

    status = pack_bytes(&src_cursor, &dst_cursor, src_end, dst_end, 1);
    if (status != 0)
        goto done;

    src_cursor = src + 1;
    status = pack_bytes(&src_cursor, &dst_cursor, src_end, dst_end, 1);
    if (status != 0)
        goto done;

    report = src + 2;
    for (uint32_t i = 0; i < *(const uint8_t *)(uintptr_t)(src + 1); ++i) {
        static const uint8_t field_sizes[] = {
            2, 1, 6, 1, 1, 1, 1, 1, 2, 1, 6, 1
        };
        uint32_t offset = 0;

        for (uint32_t j = 0; j < sizeof field_sizes; ++j) {
            src_cursor = report + offset;
            status = pack_bytes(&src_cursor, &dst_cursor, src_end, dst_end,
                                field_sizes[j]);
            if (status != 0)
                goto done;
            offset += field_sizes[j];
        }

        src_cursor = report + 24;
        status = pack_bytes(&src_cursor, &dst_cursor, src_end, dst_end,
                            *(const uint8_t *)(uintptr_t)(report + 23));
        if (status != 0)
            goto done;

        report += 254;
    }

done:
    *dst_len = (uint16_t)(dst_cursor - dst);
    return status;
}
