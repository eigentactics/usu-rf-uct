/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern int ftm_initiator_end_session_local(void);

int esp_wifi_ftm_end_session_local(void)
{
    return ftm_initiator_end_session_local();
}
