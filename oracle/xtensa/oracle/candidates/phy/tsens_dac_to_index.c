/* Written by a Claude subagent (s3-lane writer batch B) from the ESP32-S3 retail disassembly of
 * libphy.a phy_tsens.o .text.tsens_dac_to_index. */
#include <stdint.h>

/* The retail body is a chain of compares; keep GCC from turning it into a
 * rodata lookup table (an extra memory load the retail code does not make). */
__attribute__((optimize("no-tree-switch-conversion", "no-jump-tables")))
uint32_t tsens_dac_to_index(uint32_t dac)
{
    uint32_t d = dac & 0xff;

    if (d == 5)
        return 0;
    if (d == 7)
        return 1;
    if (d == 15)
        return 2;
    if (d == 11)
        return 3;
    return (d == 10) ? 4 : 5;
}
