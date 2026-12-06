/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];

/* nine argument words: six in registers, three on the caller's stack */
void phy_wftx_ref_set(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5, uint32_t s0, uint32_t s1, uint32_t s2)
{
    uint8_t *out = phy_param + 712;

    out[0] = (uint8_t)a0;
    out[1] = (uint8_t)a1;
    out[2] = (uint8_t)a2;
    out[3] = (uint8_t)a3;
    out[4] = (uint8_t)a4;
    out[5] = (uint8_t)a5;
    out[6] = (uint8_t)s0;
    out[7] = (uint8_t)(s0 >> 8);
    out[8] = (uint8_t)(s0 >> 16);
    out[9] = (uint8_t)s1;
    out[10] = (uint8_t)(s1 >> 8);
    out[11] = (uint8_t)(s1 >> 16);
    out[12] = (uint8_t)s2;
    out[13] = (uint8_t)(s2 >> 8);
    out[14] = (uint8_t)(s2 >> 16);
}
