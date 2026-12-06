/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns whatever a2 last held: the address of the second register, or the word it put there */
uint32_t start_tx_tone_step(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5)
{
    uint32_t fine = (REG(0x60006040) >> 29) & 1;
    uint32_t tone0 = (uint8_t)a0, tone1 = (uint8_t)a3;
    int32_t freq0 = (int16_t)a1, freq1 = (int16_t)a4;
    uint32_t att0 = (uint32_t)(uint8_t)(0 - a2) << 10, att1 = (uint32_t)(uint8_t)(0 - a5) << 10;
    uint32_t first, second;

    if (tone0 | tone1) {
        REG(0x60006000) &= 0xfbffffff;
        REG(0x600061e4) |= 0x400;
    } else {
        REG(0x60006000) |= 0x04000000;
        REG(0x600061e4) &= 0xfffffbff;
    }
    if (fine) {
        REG(0x60006050) = (REG(0x60006050) & 0xfffffffc) | ((uint32_t)freq0 & 3);
        REG(0x60006050) = (REG(0x60006050) & 0xfffffff3) | (((uint32_t)freq1 & 3) << 2);
        first = (tone0 << 18) | (uint32_t)(freq0 >> 2) | att0;
        REG(0x60006040) = (REG(0x60006040) & 0xf0000000) | (first & 0x0fffffff);
        second = (tone1 << 18) | (uint32_t)(freq1 >> 2) | att1;
        REG(0x60006044) = (REG(0x60006044) & 0xf0000000) | (second & 0x0fffffff);
        return 0x60006044;
    }
    first = (tone0 << 18) | (uint32_t)freq0 | att0;
    REG(0x60006040) = (REG(0x60006040) & 0xf0000000) | (first & 0x0fffffff);
    second = ((tone1 << 18) | (uint32_t)freq1 | att1) & 0x0fffffff;
    REG(0x60006044) = (REG(0x60006044) & 0xf0000000) | second;
    return second;
}
