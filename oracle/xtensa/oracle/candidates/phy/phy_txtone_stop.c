/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void target_power_backoff(uint32_t value);
extern void start_tx_tone_step(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f);
extern void chip_v7_set_chan(int32_t channel, int32_t offset);

void phy_txtone_stop(void)
{
    target_power_backoff(0);
    start_tx_tone_step(0, 0, 0, 0, 0, 0);
    REG(0x60006000) &= 0xfffffffd;
    SLOT(0xbc, void (*)(uint32_t))(0);
    chip_v7_set_chan((int8_t)phy_param[498], (int8_t)phy_param[500]);
}
