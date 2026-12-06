/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void chip_v7_set_chan(int32_t channel, int32_t offset);

/* the retail body sets a2 to 0 before it returns: an int return of 0 */
uint32_t set_chanfreq(uint32_t freq, uint32_t offset)
{
    uint32_t channel = SLOT(0x5c, uint32_t (*)(uint32_t))((uint16_t)freq);

    chip_v7_set_chan((int8_t)channel, (int8_t)offset);
    return 0;
}
