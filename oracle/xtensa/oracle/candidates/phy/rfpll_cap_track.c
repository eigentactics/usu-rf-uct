/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.rfpll_cap_track. */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t phy_param[];   /* word-aligned, so the 16-bit fields use l16/s16 like retail */
#define PARAM ((uint8_t *)phy_param)
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

extern int phy_printf(const char *fmt, ...);
extern void wait_hw_freq_busy(void);
extern int32_t rfpll_cap_correct(uint32_t cap, uint32_t mode);
extern void ulp_code_track(uint32_t report);

#define PARAM_S16(off) (*(int16_t *)(PARAM + (off)))
#define PARAM_U16(off) (*(uint16_t *)(PARAM + (off)))

typedef int32_t (*diff_fn)(int32_t);
typedef void (*void_fn)(void);
typedef int32_t (*i2c_read_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

void rfpll_cap_track(uint32_t report)
{
    uint8_t r = (uint8_t)report;
    int32_t threshold = 10;
    int32_t corrected;

    if (PARAM[0x2e2] & 1) {
        threshold = PARAM[0x2e3];
    }
    if (SLOT(0xec, diff_fn)(PARAM_S16(146) - PARAM_S16(148)) < threshold) {
        return;
    }
    if (PARAM[0x2a4] != 0) {
        return;
    }
    PARAM[0x2a4] = 1;
    PARAM[0x2a8] = 0;
    SLOT(0x204, void_fn)();
    wait_hw_freq_busy();
    corrected = rfpll_cap_correct(PARAM[155], 1);
    if (r != 0) {
        int32_t now = PARAM_S16(146);
        int32_t last = PARAM_S16(148);
        int32_t stg1 = SLOT(0x194, i2c_read_fn)(107, 0, 4, 7, 4);

        phy_printf("temp=%d,%d,delta=%d,stg1=%d\n", now, last, corrected, stg1);
    }
    PARAM_U16(148) = PARAM_U16(146);
    if (PARAM[159] != 0) {
        ulp_code_track(r);
    }
    SLOT(0x200, void_fn)();
    PARAM[0x2a4] = 0;
}
