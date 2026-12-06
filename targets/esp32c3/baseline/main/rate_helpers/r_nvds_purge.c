/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern uint8_t nvds_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*nvds_scan_fn)(uint32_t, uint8_t *, uint32_t *);
typedef void (*nvds_assert_fn)(const char *, const char *, uint32_t);
typedef void (*nvds_read_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*nvds_erase_fn)(uint32_t);
typedef uint32_t (*nvds_write_fn)(uint32_t, uint32_t, uint32_t);

static uintptr_t nvds_load_callback(const uint8_t *p)
{
    return (uintptr_t)p[0]
         | ((uintptr_t)p[1] << 8)
         | ((uintptr_t)p[2] << 16)
         | ((uintptr_t)p[3] << 24);
}

uint32_t r_nvds_purge(uint32_t capacity, uint32_t buffer)
{
    struct {
        uint8_t header[3];
        uint8_t padding;
        uint32_t next;
    } scan;

    uint32_t total = 0;
    uint32_t dest = buffer;
    uint32_t status;

    scan.next = 4;
    for (;;) {
        uint32_t offset = scan.next;
        nvds_scan_fn scan_record =
            (nvds_scan_fn)(uintptr_t)r_modules_funcs_p[608 / 4];

        status = scan_record(offset, scan.header, &scan.next);
        if (status != 0)
            break;

        if ((scan.header[1] & 5u) != 4u)
            continue;

        total += (uint32_t)scan.header[2] + 3u;
        if (total > capacity) {
            nvds_assert_fn report =
                (nvds_assert_fn)(uintptr_t)r_plf_funcs_p[8 / 4];
            report(NULL, "nvds.c", 524);
        }

        /* Keep the external memcpy call rather than inlining the copy. */
        void *(*volatile copy)(void *, const void *, size_t) = memcpy;
        copy((void *)(uintptr_t)dest, scan.header, 3);

        nvds_read_fn read_data = (nvds_read_fn)nvds_load_callback(nvds_env);
        dest += 3u;
        read_data(offset + 3u, scan.header[2], dest);
        dest += scan.header[2];
    }

    /* The terminating scan status is still in a0 at this call site. */
    nvds_erase_fn erase =
        (nvds_erase_fn)(uintptr_t)r_modules_funcs_p[580 / 4];
    erase(status);

    nvds_write_fn write_data =
        (nvds_write_fn)nvds_load_callback(nvds_env + 4);
    return write_data(4, total, buffer);
}
