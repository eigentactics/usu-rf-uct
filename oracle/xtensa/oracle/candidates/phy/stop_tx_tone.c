/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns with a2 still holding the address of the last register */
uint32_t stop_tx_tone(uint32_t mode)
{
    if (mode == 2) {
        REG(0x60006044) &= 0xfffbffff;
    } else if (mode == 3) {
        REG(0x6000604c) &= 0xfffbffff;
    } else {
        uint32_t value = REG(0x60006040);

        REG(0x60006040) = value & 0xfffbffff;
        if (mode != 1) {
            REG(0x60006044) &= 0xfffbffff;
            REG(0x6000604c) &= 0xfffbffff;
        }
    }
    REG(0x60006000) |= 0x04000000;
    REG(0x600061e4) &= 0xfffffbff;
    return 0x600061e4;
}
