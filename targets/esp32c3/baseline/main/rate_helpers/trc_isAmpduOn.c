/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pp/trc.h"

int trc_isAmpduOn(const struct trc *trc)
{
    return trc->ampdu_flags >> 7;   /* TRC_AMPDU_ON */
}
