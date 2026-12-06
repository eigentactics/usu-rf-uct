/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*pack_field_fn)(uint32_t *, uint32_t *,
                                  uint32_t, uint32_t, uint32_t);

static uint32_t pack_field(uint32_t *src, uint32_t *dst,
                           uint32_t src_end, uint32_t dst_end,
                           uint32_t width)
{
    pack_field_fn fn = (pack_field_fn)r_ip_funcs_p[41];
    return fn(src, dst, src_end, dst_end, width);
}

uint32_t hci_le_dir_adv_report_evt_pkupk(uint32_t output, uint32_t input,
                                       uint32_t output_length,
                                       uint32_t input_length)
{
    uint16_t *length = (uint16_t *)(uintptr_t)output_length;
    _Alignas(uint32_t) uint8_t scratch[18];
    uint32_t output_end;
    uint32_t input_end;
    uint32_t src;
    uint32_t dst;
    uint32_t status;

    if (input == 0) {
        *length = 0;
        return 0;
    }

    if (output == 0) {
        output = (uint32_t)(uintptr_t)scratch;
        output_end = (uint32_t)(uintptr_t)(scratch + sizeof scratch);
    } else {
        output_end = output + *length;
    }

    input_end = input + input_length;
    dst = output;

    for (uint32_t i = 0; i < 2; ++i) {
        src = input + i;
        status = pack_field(&src, &dst, input_end, output_end, 1);
        if (status != 0)
            goto done;
    }

    for (uint32_t i = 0, report = input + 2;
         i < *(const uint8_t *)(uintptr_t)(input + 1);
         ++i, report += 16) {
        static const uint8_t offsets[] = {0, 1, 2, 8, 9, 15};
        static const uint8_t widths[] = {1, 1, 6, 1, 6, 1};

        for (unsigned j = 0; j < sizeof offsets; ++j) {
            src = report + offsets[j];
            status = pack_field(&src, &dst, input_end, output_end, widths[j]);
            if (status != 0)
                goto done;
        }
    }

done:
    *length = (uint16_t)(dst - output);
    return status;
}
