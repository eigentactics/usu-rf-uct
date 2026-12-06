/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t remove_head_newline(void *input, void *output)
{
    typedef void *pointer_slot __attribute__((__may_alias__));
    unsigned char *p = input;

    while (*p == 0x0a)
        ++p;

    *(pointer_slot *)output = p;
    return 0;
}
