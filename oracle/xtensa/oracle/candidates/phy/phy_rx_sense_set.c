/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns what it read from the last register */
uint32_t phy_rx_sense_set(uint32_t sense)
{
    uint8_t s = (uint8_t)sense;
    uint32_t field = (uint32_t)s << 23;
    uint32_t old;

    REG(0x6001c010) = (REG(0x6001c010) & 0x007fffff) | field;
    REG(0x6001c014) = (REG(0x6001c014) & 0x007fffff) | field;
    REG(0x6001c044) = (REG(0x6001c044) & 0xffffff00) | s;
    old = REG(0x6001c108);
    REG(0x6001c108) = s != 0 ? (old & 0xfffffdff) : (old | 0x200);
    return old;
}
