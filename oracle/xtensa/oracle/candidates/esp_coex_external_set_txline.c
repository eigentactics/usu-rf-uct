/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern int coex_schm_status_bit_set(uint32_t type, uint32_t status);
extern int coex_schm_status_bit_clear(uint32_t type, uint32_t status);

void esp_coex_external_set_txline(uint32_t enable)
{
    if ((uint8_t)enable)
        coex_schm_status_bit_set(3, 2);
    else
        coex_schm_status_bit_clear(3, 2);
}
