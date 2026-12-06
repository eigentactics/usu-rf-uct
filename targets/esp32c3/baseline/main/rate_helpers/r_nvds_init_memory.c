/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t nvds_env[];
extern uint8_t nvds_magic_number[];

uint32_t r_nvds_init_memory(void)
{
    typedef void (*erase_fn)(uint32_t, uint32_t);
    typedef uint32_t (*write_fn)(uint32_t, uint32_t, const uint8_t *);

    erase_fn erase;
    write_fn write;
    uint32_t length;

    for (unsigned i = 0; i < sizeof erase; ++i)
        ((unsigned char *)&erase)[i] = nvds_env[8 + i];
    for (unsigned i = 0; i < sizeof length; ++i)
        ((unsigned char *)&length)[i] = nvds_env[16 + i];

    erase(0, length);

    for (unsigned i = 0; i < sizeof write; ++i)
        ((unsigned char *)&write)[i] = nvds_env[4 + i];

    return write(0, 4, nvds_magic_number);
}
