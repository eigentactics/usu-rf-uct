/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t rom_phy_ant_init(uint32_t a)
{
    REG(0x6001c11c) &= 0xffffe800;
    REG(0x6001c030) = (REG(0x6001c030) & 0xfffc07ff) | 0x0001a000;
    REG(0x6001c120) = (REG(0x6001c120) & 0x00ff00ff) | 0x1e001e00;
    return a;
}
