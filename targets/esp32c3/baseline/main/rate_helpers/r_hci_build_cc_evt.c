/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t hci_tl_env[];

typedef const uint8_t *(*cc_lookup_fn)(uint16_t);
typedef uint32_t (*cc_pack_fn)(uint8_t *, const uint8_t *,
                               uint16_t *, uint16_t, const void *);
typedef uint32_t (*cc_custom_pack_fn)(uint8_t *, const uint8_t *,
                                      uint16_t *, uint16_t);
typedef void (*cc_report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint16_t cc_load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static uint32_t cc_load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

uint32_t r_hci_build_cc_evt(void *message)
{
    uint8_t *p = message;
    uint16_t length = cc_load_le16(p + 10);
    uint16_t opcode = cc_load_le16(p + 8);
    const uint8_t *desc = ((cc_lookup_fn)r_ip_funcs_p[36])(opcode);

    if (desc != 0 && length != 0) {
        uintptr_t format = cc_load_le32(desc + 8);
        uint32_t status;

        if (format == 0) {
            status = 4;
        } else if (desc[2] & 0x80u) {
            status = ((cc_custom_pack_fn)format)(p + 12, p + 12,
                                                &length, length) & 0xffu;
        } else {
            status = ((cc_pack_fn)r_modules_funcs_p[4])(
                p + 12, p + 12, &length, length, (const void *)format);
        }

        if (status != 0)
            ((cc_report_fn)r_plf_funcs_p[3])(status, opcode, "hci_tl.c", 544);
    } else if (opcode != 0) {
        p[12] = 1;
    } else {
        ((cc_report_fn)r_plf_funcs_p[3])(0, length, "hci_tl.c", 554);
    }

    p[7] = 14;
    p[8] = (uint8_t)(length + 3u);

    uint8_t credits = hci_tl_env[21];
    p[10] = (uint8_t)opcode;
    p[11] = (uint8_t)(opcode >> 8);
    p[9] = (credits & 0x80u) ? 0 : credits;

    return (uint32_t)(uintptr_t)(p + 7);
}
