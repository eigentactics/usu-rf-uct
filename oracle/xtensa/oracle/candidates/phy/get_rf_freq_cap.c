/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void set_rfpll_freq(uint32_t mode, uint32_t freq, int32_t offset, uint32_t *scratch);
typedef uint32_t (*read_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t get_rf_freq_cap(uint32_t freq, uint32_t offset, uint32_t *scratch, uint8_t *out)
{
    uint32_t high, low;

    set_rfpll_freq(phy_param[243], (uint16_t)freq, (int16_t)offset, scratch);
    out[0] = (uint8_t)SLOT(0x194, read_fn)(98, 1, 5, 7, 0);
    high = SLOT(0x194, read_fn)(98, 1, 7, 2, 2);
    low = SLOT(0x194, read_fn)(98, 1, 6, 3, 0);
    out[1] = (uint8_t)((high << 4) | low | 0x80);
    return high << 4;
}
