/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void tx_state_set(uint32_t state);

uint32_t esp_tx_state_out(uint32_t a)
{
    tx_state_set(1);
    return a;
}
