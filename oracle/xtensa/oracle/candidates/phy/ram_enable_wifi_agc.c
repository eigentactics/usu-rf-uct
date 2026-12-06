/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_enable_wifi_agc(uint32_t a)
{
    REG(0x6001c080) &= 0xfffffffe;
    REG(0x6001c01c) = (REG(0x6001c01c) & 0xff00ffff) | 0x00200000;
    REG(0x6001c034) |= 128;
    return a;
}
