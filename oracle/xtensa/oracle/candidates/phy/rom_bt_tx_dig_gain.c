/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns with a2 holding the last word it wrote */
uint32_t rom_bt_tx_dig_gain(const uint8_t *table)
{
    uint32_t word = 0;
    int i;

    for (i = 0; i < 4; i++) {
        const uint8_t *p = table + 4 * i;

        word = (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
        REG(0x60006014 + 4 * i) = word;
    }
    return word;
}
