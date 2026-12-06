#include <stdint.h>

uint32_t read_hw_noisefloor(void)
{
    uint32_t field =
        *(volatile uint32_t *)(uintptr_t)0x6001c08cu & 0xfffu;

    /* Match the arithmetic right shift by rounding the negative result down. */
    return 0u - ((0x1000u - field + 3u) / 4u);
}
