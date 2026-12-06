/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t rom_write_txrate_power_offset(uint32_t a)
{
    static const uint32_t words[16] = {
        0x00000000, 0x11111111, 0x00000000, 0x11111111, 0x44445555, 0x22223333, 0x44445555, 0x22223333,
        0xa666a666, 0xb777b777, 0xc888c888, 0xd999d999, 0x76543210, 0xfedcba98, 0x76543210, 0xfedcba98
    };
    int i;

    for (i = 0; i < 16; i++) {
        REG(0x60006180 + 4 * i) = words[i];
    }
    return a;
}
