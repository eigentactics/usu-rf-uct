/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ftm.h"

extern void ftm_initiator_session_end(void);

void ftm_initiator_on_disconnect(void)
{
    if (s_ftm_initiator != NULL)
        ftm_initiator_session_end();
}
