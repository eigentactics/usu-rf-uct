/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef const void *(*event_lookup_fn)(uint32_t);
typedef uint32_t (*event_pack_fn)(void *, const void *, uint16_t *,
                                  uint16_t, const void *);
typedef void (*event_report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static uint16_t read_le16(const unsigned char *p)
{
    return (uint16_t)((uint32_t)p[0] | ((uint32_t)p[1] << 8));
}

static uint32_t read_le32(const unsigned char *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static void report_event(uint32_t first, uint32_t second, uint32_t line)
{
    ((event_report_fn)r_plf_funcs_p[3])(first, second, "hci_tl.c", line);
}

uint32_t r_hci_build_evt(void *message)
{
    unsigned char *msg = message;
    unsigned char *header = msg + 10;
    uint16_t packed_length = read_le16(header);
    uint16_t raw_code = read_le16(msg + 8);
    uint8_t event_code = (uint8_t)raw_code;

    if (raw_code > UINT8_MAX)
        report_event(raw_code, 0, 591);

    const unsigned char *descriptor =
        ((event_lookup_fn)r_ip_funcs_p[38])(event_code);

    if (descriptor == 0) {
        report_event(event_code, 0, 632);
        return (uint32_t)(uintptr_t)header;
    }

    uint32_t pack_entry = read_le32(descriptor + 4);
    uint32_t status;

    if (pack_entry == 0) {
        status = read_le16(header) != 0 ? 4u : 0u;
    } else {
        unsigned char *payload = msg + 12;
        uint16_t input_length = packed_length;
        const void *pack_info = (const void *)(uintptr_t)pack_entry;

        if (descriptor[2] == 0) {
            status = ((event_pack_fn)r_modules_funcs_p[4])(
                payload, payload, &packed_length, input_length, pack_info);
        } else {
            status = (uint8_t)((event_pack_fn)(uintptr_t)pack_entry)(
                payload, payload, &packed_length, input_length, pack_info);
        }
    }

    if (status != 0)
        report_event(status, event_code, 619);

    if (read_le16(header) < packed_length)
        report_event(status, event_code, 622);

    header[0] = event_code;
    header[1] = (uint8_t)packed_length;
    return (uint32_t)(uintptr_t)header;
}
