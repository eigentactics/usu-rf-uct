/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void wifi_rifs_mode_en(uint32_t en);

uint32_t phy_rx_rifs_en(uint32_t en)
{
    wifi_rifs_mode_en((uint8_t)en);
    return en;
}
