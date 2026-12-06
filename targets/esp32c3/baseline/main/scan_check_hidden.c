/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "scan_check_hidden.h"

#include <inttypes.h>
#include <stdatomic.h>
#include <stdio.h>

extern int scan_check_hidden_retail(const uint8_t *element);

static _Atomic uint32_t calls;

// Caller guarantees that the buffer contains the header and all payload bytes.
int scan_check_hidden(const uint8_t *element)
{
    atomic_fetch_add_explicit(&calls, 1, memory_order_relaxed);
    for (unsigned i = 0; i < element[1]; ++i) {
        if (element[2 + i] != 0) {
            return 0;
        }
    }
    return 1;
}

uint32_t scan_check_hidden_call_count(void)
{
    return atomic_load_explicit(&calls, memory_order_relaxed);
}

bool check_scan_check_hidden(void)
{
    // The visible SSID is from the controlled channel-6 beacon fixture.
    const uint8_t captured[] = "\x00\x0f" "C3-Prime-Oracle";
    uint8_t element[257] = {0};
    uint32_t cases = 1;
    if (scan_check_hidden_retail(captured) != 0 || scan_check_hidden(captured) != 0) {
        puts("HIDDEN ABI FAIL on captured SSID");
        return false;
    }

    // Exercise every possible length and each possible first nonzero position.
    for (unsigned length = 0; length <= UINT8_MAX; ++length) {
        element[1] = length;
        if (scan_check_hidden_retail(element) != 1 || scan_check_hidden(element) != 1) {
            printf("HIDDEN ABI FAIL length=%u all-zero\n", length);
            return false;
        }
        ++cases;
        for (unsigned i = 0; i < length; ++i) {
            element[i + 2] = 0x80;
            if (scan_check_hidden_retail(element) != 0 || scan_check_hidden(element) != 0) {
                printf("HIDDEN ABI FAIL length=%u nonzero_index=%u\n", length, i);
                return false;
            }
            ++cases;
            element[i + 2] = 0;
        }
    }
    printf("HIDDEN ABI PASS cases=%" PRIu32 "\n", cases);
    return true;
}
