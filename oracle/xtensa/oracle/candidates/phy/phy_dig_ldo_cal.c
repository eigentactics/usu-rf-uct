/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * phy_dig_ldo_cal (libphy.a phy_feature.o).  The result is the last LDO code tried (the value left
 * in a2 at return).  When all ten codes run without crossing the threshold, the retail debug print
 * reads one sample past the ten it stored; this translation keeps that read (samples[10]). */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*sar_fn)(uint32_t);
extern void ets_delay_us(uint32_t us);
extern int phy_printf(const char *fmt, ...);

uint32_t phy_dig_ldo_cal(uint32_t debug)
{
    uint16_t samples[11];
    uint8_t dbg = (uint8_t)debug;
    int32_t limit = (int32_t)(*(uint16_t *)(phy_param + 222) * 120) / 100;
    uint16_t threshold = (uint16_t)limit;
    uint32_t index = 0;
    uint32_t code = 20;
    uint8_t last = 0;
    uint8_t result = 0;
    uint8_t j;

    SLOT(0x198, mask_fn)(105, 0, 7, 3, 3, 1);
    SLOT(0x198, mask_fn)(105, 0, 7, 1, 0, 2);
    for (;;) {
        uint16_t sum = 0;
        uint16_t average;
        uint8_t k;

        SLOT(0x198, mask_fn)(109, 0, 6, 4, 0, code);
        ets_delay_us(100);
        last = (uint8_t)index;
        result = (uint8_t)code;
        for (k = 4; k != 0; k--) {
            sum = (uint16_t)(sum + SLOT(0x12c, sar_fn)(3));
        }
        average = sum >> 2;
        samples[index] = average;
        if (threshold < average) {
            break;
        }
        index++;
        code++;
        if (index == 10) {
            last = 10;
            break;
        }
    }
    SLOT(0x198, mask_fn)(105, 0, 7, 3, 3, 0);
    SLOT(0x198, mask_fn)(105, 0, 7, 1, 0, 0);
    if (dbg != 0) {
        for (j = 0; j <= last; j++) {
            phy_printf("ldo_cal: %d,%d,%d\n", j + 20, samples[j], (uint16_t)limit);
        }
    }
    return result;
}
