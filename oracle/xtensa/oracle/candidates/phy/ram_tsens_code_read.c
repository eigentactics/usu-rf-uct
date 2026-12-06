/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t ram_tsens_code_read(void)
{
    REG(0x60008850) |= 0x01000000;
    REG(0x60008850) &= 0xfeffffff;
    return REG(0x60008850) & 0xff;
}
