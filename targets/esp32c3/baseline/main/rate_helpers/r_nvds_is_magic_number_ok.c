/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t nvds_env[];
extern uint8_t nvds_magic_number[];

typedef void (*nvds_read_fn)(uint32_t offset, uint32_t length, uint8_t *buffer);
typedef nvds_read_fn nvds_read_slot __attribute__((__may_alias__));

uint32_t r_nvds_is_magic_number_ok(void)
{
    _Alignas(uint32_t) uint8_t buffer[4];
    nvds_read_fn read = *(const nvds_read_slot *)(const void *)nvds_env;

    read(0, 4, buffer);
    return memcmp(buffer, nvds_magic_number, 4) == 0;
}
