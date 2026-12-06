/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void set_chanfreq(uint32_t frequency, int32_t offset);

uint32_t phy_change_channel(uint32_t frequency, uint32_t unused1, uint32_t unused2, uint32_t offset)
{
    (void)unused1;
    (void)unused2;
    set_chanfreq((uint16_t)frequency, (int8_t)offset);
    return 0;
}
