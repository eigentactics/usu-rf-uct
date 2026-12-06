/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * get_power_atten (libphy.a phy_tx_cal.o). */
#include <stdint.h>

extern void start_tx_tone_step(uint32_t mode, int32_t tone, uint32_t atten, uint32_t a, uint32_t b,
                               uint32_t c);
extern void ets_delay_us(uint32_t us);
extern int32_t get_power_db(uint32_t measurement);
extern int phy_printf(const char *fmt, ...);

int32_t get_power_atten(int16_t tone, int8_t atten, uint8_t target, uint16_t measurement, uint8_t debug)
{
    int16_t current = atten;
    int16_t previous_atten = 0;
    int16_t previous_power = 0;
    uint32_t round = 0;

    for (;;) {
        int16_t power, difference, next;
        int32_t step;

        start_tx_tone_step(1, tone, (uint8_t)current, 0, 0, 0);
        ets_delay_us(2);
        power = (int16_t)(get_power_db(measurement) >> 2);
        difference = (int16_t)(power - target);
        if (round != 0 && previous_atten < current && previous_power < power) {
            current = (int16_t)(previous_atten - 20);
        }
        if (debug != 0) {
            phy_printf("%d, atten=%d, pwr=%d, %d, %d\n", round, current, power, target, difference);
        }
        if ((uint16_t)(difference + 3) < 7) {
            return current;
        }
        step = difference > 0 ? difference : (difference * 3) / 4;
        next = (int16_t)(step + current);
        if (next < 0) {
            return 0;
        }
        if (next > 120) {
            return 120;
        }
        round++;
        previous_power = power;
        if (round == 6) {
            return next;
        }
        previous_atten = current;
        current = next;
    }
}
