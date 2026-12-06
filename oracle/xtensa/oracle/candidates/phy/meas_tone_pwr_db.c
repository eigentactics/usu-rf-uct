/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_pwdet.o .text.meas_tone_pwr_db. */
#include <stdint.h>

extern void start_tx_tone_step(uint32_t enable, int32_t step, uint32_t tone,
                               uint32_t a3, uint32_t a4, uint32_t a5);
extern int32_t get_power_db(uint32_t arg);
extern void stop_tx_tone(uint32_t enable);

/* Start a tone, average four power readings (rounded /8 of the sum, i.e. a quarter-dB scale),
 * stop the tone and return the signed 16-bit result. */
uint32_t meas_tone_pwr_db(uint32_t tone, uint32_t step, uint32_t power_arg)
{
    uint16_t p = (uint16_t)power_arg;
    int16_t acc = 0;
    int i;

    start_tx_tone_step(1, (int16_t)step, (uint8_t)tone, 0, 0, 0);
    for (i = 4; i != 0; i--)
        acc = (int16_t)(get_power_db(p) + acc);
    int32_t r = ((int32_t)acc + 4) / 8;
    stop_tx_tone(1);
    return (uint32_t)(int32_t)(int16_t)r;
}
