/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

void get_iq_value(int8_t *out, uint32_t packed, uint32_t wide)
{
    uint32_t word = (uint16_t)packed;
    int32_t i = (int32_t)(word >> 6);
    int32_t q = (int32_t)(word & 0x3f);

    if ((uint8_t)wide != 0) {
        i &= 0x3f;
        if (i > 31) {
            i -= 64;
        }
    } else {
        i &= 0x1f;
        if (i > 15) {
            i -= 32;
        }
    }
    out[0] = (int8_t)i;
    if (q > 31) {
        q -= 64;
    }
    out[1] = (int8_t)q;
}
