/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *(*lookup_fn)(uint32_t);
typedef void *pack_fn_any;
typedef uint32_t (*pack_fn)(uint8_t *, const uint8_t *, uint16_t *,
                            uint32_t, pack_fn_any);
typedef void (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint16_t load_le16(const uint8_t *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

static void report(uint32_t value, uint32_t subevent, uint32_t line)
{
    ((report_fn)r_plf_funcs_p[3])(value, subevent, "hci_tl.c", line);
}

uint32_t r_hci_build_le_evt(void *message)
{
    uint8_t *header = (uint8_t *)message + 10;
    uint8_t *payload = header + 2;
    uint16_t length = load_le16(header);
    uint32_t subevent = payload[0];
    lookup_fn lookup = (lookup_fn)r_ip_funcs_p[subevent <= 239 ? 39 : 40];
    const uint8_t *descriptor = lookup(subevent);
    pack_fn pack;
    uint32_t status;

    if (descriptor == 0) {
        report(subevent, 0, 760);
        return (uint32_t)(uintptr_t)header;
    }

    __builtin_memcpy(&pack, __builtin_assume_aligned(descriptor + 4, 4),
                     sizeof pack);
    if (pack == 0) {
        status = 4;
    } else if (descriptor[2] != 0) {
        status = pack(payload, payload, &length, length, (pack_fn_any)pack) & UINT32_C(0xff);
    } else {
        pack_fn generic_pack = (pack_fn)r_modules_funcs_p[4];
        /* r_co_util_pack(out, in, out_len, in_len, format): the format is the
           descriptor's word at +4, as retail passes it. */
        status = generic_pack(payload, payload, &length, length, (pack_fn_any)pack);
    }

    if (status != 0)
        report(status, subevent, 747);

    if (length > load_le16(header))
        report(length, subevent, 748);

    if (status == 0) {
        header[0] = 0x3e;
        header[1] = (uint8_t)length;
    }

    return (uint32_t)(uintptr_t)header;
}
