/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern int ftm_initiator_get_report_local(void *, uint8_t);

int esp_wifi_ftm_get_report_local(void *arg)
{
    const unsigned char *bytes = arg;
    uint8_t count = bytes[4];
    void *report;

    memcpy(&report, bytes, sizeof report);
    return ftm_initiator_get_report_local(report, count);
}
