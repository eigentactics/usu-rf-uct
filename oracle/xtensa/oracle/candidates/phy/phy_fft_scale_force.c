/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t phy_fft_scale_force(uint32_t enable, uint32_t scale)
{
    uint32_t bit = ((uint32_t)(uint8_t)enable << 19) & 0x00080000;

    REG(0x6001cc00) = (REG(0x6001cc00) & 0xf00fffff) | ((uint32_t)(uint8_t)scale << 20);
    REG(0x6001cc00) &= 0xfff7ffff;
    REG(0x6001cc00) = (REG(0x6001cc00) & 0xfff7ffff) | bit;
    return bit;
}
