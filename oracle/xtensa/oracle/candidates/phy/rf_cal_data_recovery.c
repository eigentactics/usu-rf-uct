/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>
#include <string.h>

extern uint16_t phy_param[];

uint32_t rf_cal_data_recovery(uint16_t *data)
{
    uint16_t first, second;

    memcpy((uint8_t *)phy_param + 0x120, (uint8_t *)data + 300, 236);
    first = data[115];
    second = data[116];
    phy_param[109] = first;
    phy_param[110] = second;
    return second;
}
