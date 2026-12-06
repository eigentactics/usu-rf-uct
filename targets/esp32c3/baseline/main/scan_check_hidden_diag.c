/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Board-only diagnostics retained when the function body comes from Rust. */
#include "scan_check_hidden.h"
#include <inttypes.h>
#include <stdio.h>

extern int scan_check_hidden(const uint8_t *);
extern int scan_check_hidden_retail(const uint8_t *);

bool check_scan_check_hidden(void)
{
    const uint8_t captured[] = "\x00\x0f" "C3-Prime-Oracle";
    uint8_t element[257] = {0};
    uint32_t cases = 1;
    if (scan_check_hidden_retail(captured) != 0 || scan_check_hidden(captured) != 0)
        return false;
    for (unsigned length = 0; length <= UINT8_MAX; ++length) {
        element[1] = length;
        if (scan_check_hidden_retail(element) != 1 || scan_check_hidden(element) != 1)
            return false;
        ++cases;
        for (unsigned i = 0; i < length; ++i) {
            element[i + 2] = 0x80;
            if (scan_check_hidden_retail(element) != 0 || scan_check_hidden(element) != 0)
                return false;
            ++cases;
            element[i + 2] = 0;
        }
    }
    printf("HIDDEN ABI PASS cases=%" PRIu32 "\n", cases);
    return true;
}
