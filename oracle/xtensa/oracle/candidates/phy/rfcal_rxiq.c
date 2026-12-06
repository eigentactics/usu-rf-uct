/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void start_tx_tone_step(uint32_t a, int32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f);
extern void rxiq_cover_mg_mp(uint32_t a, uint8_t *first, uint8_t *second, uint32_t d);
extern void stop_tx_tone(uint32_t mode);

uint32_t rfcal_rxiq(uint32_t a, uint32_t b, uint32_t c, uint8_t *result, uint32_t e)
{
    uint8_t out[8];

    REG(0x6000607c) |= 0x08000000;
    REG(0x6000607c) &= 0xefffffff;
    start_tx_tone_step(1, (int16_t)b, (uint8_t)c, 0, 0, 0);
    rxiq_cover_mg_mp((uint8_t)a, &out[1], &out[0], (uint8_t)e);
    stop_tx_tone(1);
    result[0] = out[1];
    result[1] = out[0];
    return out[0];
}
