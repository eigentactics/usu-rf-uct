/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern int coex_core_pti_set(uint32_t event, uint32_t pti);

int coex_pti_set(uint32_t event, uint32_t pti)
{
    return coex_core_pti_set(event, (uint8_t)pti);
}
