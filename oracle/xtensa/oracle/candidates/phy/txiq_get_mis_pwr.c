/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);
extern uint32_t txtone_linear_pwr(void);

void txiq_get_mis_pwr(uint32_t mode, uint32_t offset, uint32_t phase, uint16_t *first_out, uint16_t *second_out)
{
    uint8_t m = (uint8_t)mode;
    int32_t p = (int16_t)phase;
    uint32_t value = (uint32_t)(p >> 2) | 0x002c0000 | ((uint32_t)m << 26) | ((uint32_t)(uint8_t)(0 - offset) << 10);
    uint32_t field;

    REG(0x60006040) = (REG(0x60006040) & 0xf0000000) | (value & 0x0fffffff);
    REG(0x60006050) = (REG(0x60006050) & 0xfffffffc) | ((uint32_t)p & 3);
    ets_delay_us(2);
    *first_out = (uint16_t)txtone_linear_pwr();
    field = (((uint32_t)(m ^ 1) & 1) | ((uint32_t)m << 3)) & 15;
    REG(0x60006040) = (REG(0x60006040) & 0xf0ffffff) | (field << 24);
    ets_delay_us(2);
    *second_out = (uint16_t)txtone_linear_pwr();
}
