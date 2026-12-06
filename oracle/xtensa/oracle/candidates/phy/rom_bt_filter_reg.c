/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t rom_bt_filter_reg(uint32_t a)
{
    REG(0x6001104c) |= 16;
    REG(0x60006100) |= 0x00400000;
    REG(0x60006100) |= 0x02000000;
    REG(0x60006100) = (REG(0x60006100) & 0xfe7fffff) | 0x00800000;
    return a;
}
