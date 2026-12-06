/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t arga[8];
extern uint8_t argb[8];
extern uint8_t my_samp[8];

typedef void (*polling_callback)(void);

extern void cmd_polling_test0(void);
extern void cmd_polling_test1(void);
extern void cmd_polling_test2(void);
extern void cmd_polling_test3(void);

extern void cmd_polling_start(uint32_t);
extern uint32_t cmd_polling_attach(uint32_t, uint32_t,
                                  polling_callback, uintptr_t);

static inline void store_word(uint8_t *dst, uint32_t value)
{
    /* The pinned target uses little-endian word representation. */
    __builtin_memcpy(dst, &value, sizeof value);
}

uint32_t cmd_polling_test(void)
{
    store_word(arga + 4, 9);
    store_word(arga, 8);
    store_word(argb, 6);
    store_word(argb + 4, 7);
    store_word(my_samp, 37);
    store_word(my_samp + 4, 98);

    cmd_polling_start(1000000);
    cmd_polling_attach(1, 0, cmd_polling_test0, 3);
    cmd_polling_attach(0, 0, cmd_polling_test1, 0);
    cmd_polling_attach(0, 0, cmd_polling_test2, (uintptr_t)my_samp);
    cmd_polling_attach(1, 1, cmd_polling_test0, 9);
    return cmd_polling_attach(0, 0, cmd_polling_test3, 0);
}
