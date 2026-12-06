/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct flash_init_state {
    uint32_t buffer_address;
    uint32_t reserved_word;
    unsigned char identification;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct flash_init_state, reserved_word) == 4,
               "unexpected word offset");
_Static_assert(offsetof(struct flash_init_state, identification) == 8,
               "unexpected identification offset");

/*
 * Bind these references to the original storage. The .L anchors are local
 * to flash.o, so a separately linked replacement needs those symbols exposed.
 */
extern volatile uint32_t flash_buffer_address __asm__("w59_flash_LANCHOR1");
extern volatile struct flash_init_state flash_state __asm__("w59_flash_LANCHOR0");

extern const volatile unsigned char sdk_cfg_priv_opts[];
extern uint32_t r_flash_identify(volatile unsigned char *out, uint32_t arg);

/* Use a separate C name so the compiler emits the external memset call. */
extern void *flash_memset(void *dest, int value, size_t size) __asm__("memset");

uint32_t r_flash_init(void)
{
    uint32_t address = flash_buffer_address;
    unsigned char enabled = sdk_cfg_priv_opts[9];

    flash_state.buffer_address = address;
    flash_state.reserved_word = 0;
    flash_state.identification = 0;

    if (enabled == 0)
        return address;

    flash_memset((void *)(uintptr_t)address, 255, 2048);
    return r_flash_identify(&flash_state.identification, 0);
}
