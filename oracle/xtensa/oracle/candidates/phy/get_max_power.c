/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

uint32_t get_max_power(void)
{
    int8_t best = (int8_t)phy_param[244];
    int i;

    for (i = 0; i < 13; i++) {
        int8_t power = (int8_t)phy_param[245 + i];

        if (power > best) {
            best = power;
        }
    }
    return (uint8_t)best;
}
