/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_ll_qa_test_enable(uint32_t a0);

uint32_t esp_ble_qa_test_enable(uint32_t a0)
{
    return ble_ll_qa_test_enable(a0);
}
