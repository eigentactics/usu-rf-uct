/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t nvds_env[];
extern void **r_plf_funcs_p;

typedef uint32_t nvds_word_t __attribute__((__may_alias__));
typedef void (*nvds_read_fn)(uint32_t, uint32_t, uint8_t *);
typedef void (*nvds_report_fn)(const char *, const char *, uint32_t);

uint32_t r_nvds_walk_tag(uint32_t offset, uint32_t header_addr,
                         uint32_t next_addr)
{
    uint8_t *header = (uint8_t *)(uintptr_t)header_addr;
    nvds_read_fn read_header =
        (nvds_read_fn)(uintptr_t)*(const nvds_word_t *)(nvds_env + 0);

    read_header(offset, 3u, header);

    if (header[0] == 0xffu)
        return 2u;

    uint32_t next = offset + 3u + (uint32_t)header[2];
    *(nvds_word_t *)(uintptr_t)next_addr = next;

    uint32_t limit = *(const nvds_word_t *)(nvds_env + 16);
    if (next <= limit - 1u)
        return 0u;

    nvds_report_fn report = (nvds_report_fn)r_plf_funcs_p[2];
    /* The contents of the original .LC0 literal were not supplied. */
    report((const char *)0, "nvds.c", 409u);
    return 6u;
}
