/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*lookup_fn)(uint32_t, uint32_t, uint16_t *, uint32_t);
typedef uint32_t (*unpack_fn)(uint32_t, uint32_t, uint16_t *, uint32_t, const uint8_t *);
typedef uint8_t *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*send_fn)(uint8_t *);
typedef uint32_t (*report_fn)(uint32_t, uint32_t, const char *, uint32_t);

static const uint8_t formats[] = {
    0x42, 0x48, 0x00, 0x00, 0x42, 0x36, 0x42, 0x00
};

/* Retain the library calls even when their sizes are compile-time constants. */
static int (*volatile compare_bytes)(const void *, const void *, size_t) = memcmp;
static void *(*volatile copy_bytes)(void *, const void *, size_t) = memcpy;

static const uint8_t *load_format(const uint8_t *desc)
{
    uint32_t address = (uint32_t)desc[8]
                     | ((uint32_t)desc[9] << 8)
                     | ((uint32_t)desc[10] << 16)
                     | ((uint32_t)desc[11] << 24);
    return (const uint8_t *)(uintptr_t)address;
}

uint32_t r_hci_cmd_reject(void *descriptor, uint32_t opcode,
                          uint32_t status, uint32_t parameters)
{
    const uint8_t *desc = descriptor;
    uint8_t *event;

    if (desc == NULL || load_format(desc) == NULL) {
        alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
        event = alloc(desc == NULL ? 0x1101u : 0x1102u, 0, opcode, 1);
        event[0] = (uint8_t)status;
    } else {
        uint16_t length;
        uint32_t result;

        if (desc[2] & 0x80u) {
            lookup_fn lookup = (lookup_fn)(uintptr_t)load_format(desc);
            result = lookup(0, 0, &length, 0) & 0xffu;
        } else {
            /* r_co_util_unpack(out, in, out_len, in_len, format) */
            unpack_fn unpack = (unpack_fn)r_modules_funcs_p[6];
            result = unpack(0, 0, &length, 0xffffu, load_format(desc));
        }

        if (result != 0) {
            report_fn report = (report_fn)r_plf_funcs_p[3];
            return report(result, opcode, "hci_tl.c", 447);
        }

        const uint8_t *format = load_format(desc);
        int is_bh = compare_bytes(format, formats, 2) == 0;
        uint32_t event_length = length;
        alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];

        if (is_bh) {
            const uint8_t *src = (const uint8_t *)(uintptr_t)parameters;
            event = alloc(0x1101u, 0, opcode, event_length);
            event[0] = (uint8_t)status;
            event[2] = src[0];
            event[3] = src[1];
        } else {
            int is_b6b = compare_bytes(format, formats + 4, 3) == 0;
            event = alloc(0x1101u, 0, opcode, event_length);
            event[0] = (uint8_t)status;
            if (is_b6b)
                copy_bytes(event + 1, (const void *)(uintptr_t)parameters, 6);
        }
    }

    return ((send_fn)r_ip_funcs_p[35])(event);
}
