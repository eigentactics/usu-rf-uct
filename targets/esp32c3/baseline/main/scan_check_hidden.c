/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * The graded body alone: the oracle compiles this file as it is. The board self-test is in
 * scan_check_hidden_diag.c; the stock-scan call counter of the C3_REPLACE_SCAN_CHECK_HIDDEN
 * pilot is in scan_check_hidden_pilot.c (that build renames this body).
 */
#include <stdint.h>

// Caller guarantees that the buffer contains the header and all payload bytes.
int scan_check_hidden(const uint8_t *element)
{
    for (unsigned i = 0; i < element[1]; ++i) {
        if (element[2 + i] != 0) {
            return 0;
        }
    }
    return 1;
}
