/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*hci_pkupk_step_fn)(uint32_t *, uint32_t *,
                                      uint32_t, uint32_t, uint32_t);

uint32_t hci_host_nb_cmp_pkts_cmd_pkupk(uint32_t output, uint32_t input,
                                      uint32_t output_length, uint32_t input_length)
{
    uint16_t *length = (uint16_t *)(uintptr_t)output_length;

    if (input == 0) {
        *length = 46;
        return 0;
    }

    uint32_t input_cursor = input;
    uint32_t output_cursor = output;
    const uint32_t input_end = input + input_length;
    const uint32_t output_end = output + *length;
    const unsigned char *count = (const unsigned char *)(uintptr_t)input;

    uint32_t status = ((hci_pkupk_step_fn)r_ip_funcs_p[41])(
        &input_cursor, &output_cursor, input_end, output_end, 1);

    if (status == 0) {
        uint32_t index = 0;

        while (index < *count && output_cursor - output <= 46u) {
            const uint32_t next = index + 1u;
            const uint32_t offset = 2u * next;

            output_cursor = output + offset;
            status = ((hci_pkupk_step_fn)r_ip_funcs_p[41])(
                &input_cursor, &output_cursor, input_end, output_end, 2);
            if (status != 0)
                break;

            output_cursor = output + offset + 22u;
            status = ((hci_pkupk_step_fn)r_ip_funcs_p[41])(
                &input_cursor, &output_cursor, input_end, output_end, 2);
            if (status != 0)
                break;

            index = (uint8_t)next;
        }
    }

    *length = (uint16_t)(output_cursor - output);
    return status;
}
