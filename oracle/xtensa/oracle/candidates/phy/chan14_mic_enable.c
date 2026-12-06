/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void chan14_mic_cfg(uint32_t zero);

uint32_t chan14_mic_enable(uint32_t enable, uint32_t value)
{
    uint8_t on = (uint8_t)enable;

    phy_param[230] = on;
    if (on == 0) {
        chan14_mic_cfg(0);
    } else {
        int8_t level = (int8_t)value;

        phy_param[228] = (uint8_t)(level < 48 ? level : 48);
    }
    return enable;
}
