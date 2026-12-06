/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void freq_get_i2c_data(void *, void *, void *, void *,
                              void *, void *, void *, uint32_t, void *);
extern uint32_t freq_i2c_write_set(void *, void *, void *, void *,
                                   void *, void *, void *, uint32_t, void *);

uint32_t freq_i2c_data_write(void)
{
    /* Eight word-aligned scratch slots, each 12 bytes apart. */
    uint32_t scratch[8][3];

    freq_get_i2c_data(scratch[0], scratch[1], scratch[2], scratch[7],
                      scratch[4], scratch[3], scratch[5], 10u, scratch[6]);

    return freq_i2c_write_set(scratch[0], scratch[1], scratch[2], scratch[7],
                              scratch[4], scratch[3], scratch[5], 10u,
                              scratch[6]);
}
