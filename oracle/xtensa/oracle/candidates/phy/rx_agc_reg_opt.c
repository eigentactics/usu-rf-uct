/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void rx_agc_reg_opt(void)
{
    REG(0x6001c1b0) = (REG(0x6001c1b0) & 0xf01fffff) | 0x04000000;
    (void)REG(0x6001c068);          /* retail reads the register before it overwrites it */
    REG(0x6001c068) = 1028;
    REG(0x6001c05c) = (REG(0x6001c05c) & 0xfff80000) | 0x4e20;
    REG(0x6001c134) = (REG(0x6001c134) & 0xfffff000) | 0xa60;
    REG(0x6001c134) = (REG(0x6001c134) & 0xf8ffffff) | 0x05000000;
}
