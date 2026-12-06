/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int chm_get_snd_chan_mode(uint8_t);

void chm_set_snd_chan(uint8_t *chan)
{
    unsigned int mode = (unsigned int)chm_get_snd_chan_mode(chan[0]);

    /* Bit 1 takes precedence over bit 0. */
    chan[1] = (uint8_t)((mode & 2u) ? 2u : (mode & 1u));
}
