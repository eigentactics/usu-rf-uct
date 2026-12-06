/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_wifi_track_tx_power(uint32_t a, uint32_t b)
{
    SLOT(0x268, void (*)(uint32_t, uint32_t, uint32_t))(0, (uint8_t)a, (uint8_t)b);
    return a;
}
