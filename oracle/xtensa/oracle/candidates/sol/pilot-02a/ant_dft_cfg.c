#include <stdbool.h>
#include <stdint.h>

void ant_dft_cfg(bool default_ant)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x6001c11c);
    const uint32_t antenna_mask = UINT32_C(1) << 11;
    const uint32_t current = *reg;

    /* Read the argument byte so the mask applies to its raw low bit. */
    const unsigned char argument =
        *(const volatile unsigned char *)&default_ant;

    *reg = (current & ~antenna_mask) |
           (((uint32_t)argument & UINT32_C(1)) << 11);
}
