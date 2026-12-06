/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void rfpll_set_freq(uint32_t freq, uint32_t mode, int32_t offset, uint32_t *out);
extern void write_rfpll_sdm(uint32_t *out);
extern void restart_cal(void);
extern void wait_rfpll_cal_end(void);
extern void ets_delay_us(uint32_t us);
extern void rfpll_cap_init_cal(void);

uint32_t set_rfpll_freq(uint32_t mode, uint32_t freq, uint32_t offset, uint32_t *out)
{
    uint8_t m = (uint8_t)mode;

    SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(98, 1, 11, 6, 6, 0);
    rfpll_set_freq((uint16_t)freq, m, (int16_t)offset, out);
    write_rfpll_sdm(out);
    restart_cal();
    wait_rfpll_cal_end();
    ets_delay_us(5);
    rfpll_cap_init_cal();
    return m;
}
