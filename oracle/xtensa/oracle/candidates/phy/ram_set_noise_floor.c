/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_set_noise_floor(uint32_t a)
{
    return a;
}
