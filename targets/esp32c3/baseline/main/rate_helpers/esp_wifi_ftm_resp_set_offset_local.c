/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ftm_responder_set_offset(int16_t);

int esp_wifi_ftm_resp_set_offset_local(int16_t *offset)
{
    return ftm_responder_set_offset(*offset);
}
