/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

uint32_t rom_index_to_txbbgain(uint32_t index)
{
    switch ((uint8_t)index) {
    case 0: return 0;
    case 1: return 128;
    case 2: return 256;
    case 3: return 32;
    case 4: return 160;
    default: return 128;
    }
}
