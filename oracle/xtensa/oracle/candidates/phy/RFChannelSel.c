/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void chip_v7_set_chan(int32_t channel, int32_t offset);

uint32_t RFChannelSel(uint32_t channel, uint32_t offset)
{
    chip_v7_set_chan((int8_t)channel, (int8_t)offset);
    return channel;
}
