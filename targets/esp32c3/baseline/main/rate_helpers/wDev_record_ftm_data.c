/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wDev_record_ftm_data_local(void *);

void wDev_record_ftm_data(void *context, void *frame)
{
    const unsigned char *bytes = frame;

    /* On little-endian RV32, the halfword mask selects bits in byte 0. */
    if ((bytes[0] & 0xf0u) == 0xd0u && (bytes[4] & 1u) == 0)
        wDev_record_ftm_data_local(context);
}
