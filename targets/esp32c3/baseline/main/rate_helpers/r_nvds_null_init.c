/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t nvds_env[24];
extern void nvds_null_read(void);
extern void nvds_null_write(void);
extern void nvds_null_erase(void);

typedef uint32_t nvds_word_t __attribute__((__may_alias__));

uint32_t r_nvds_null_init(void)
{
    volatile nvds_word_t *const env = (volatile nvds_word_t *)(void *)nvds_env;

    env[0] = (uint32_t)(uintptr_t)&nvds_null_read;
    env[1] = (uint32_t)(uintptr_t)&nvds_null_write;
    env[3] = 0;
    env[4] = 0;
    env[5] = 0;
    env[2] = (uint32_t)(uintptr_t)&nvds_null_erase;

    return 0;
}
