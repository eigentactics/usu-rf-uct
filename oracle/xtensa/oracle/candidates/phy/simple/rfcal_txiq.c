/* Simplified from candidates/phy/rfcal_txiq.c (eeba3971c): frame-layout workarounds removed: __attribute__((optimize("no-gcse"))),
 * the frame struct (res[2] + 14 padding bytes + volatile spill word); res is a 2-byte local, saved a plain local. */
/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.rfcal_txiq. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

typedef void (*force_fn)(uint32_t, uint32_t, uint32_t);
typedef uint32_t (*get_force_fn)(uint32_t, uint32_t);
typedef void (*one_fn)(uint32_t);

extern void txcal_debuge_mode(void);
extern void txcal_work_mode(void);
extern void txdc_cal_v70(uint32_t output_addr);
extern uint32_t get_power_atten(uint32_t iq, int32_t atten, uint32_t a, uint32_t b, uint32_t c);
extern void txiq_cover(uint32_t setting, uint32_t parameter, int8_t *output);

void rfcal_txiq(uint32_t setting, uint32_t dc_arg, uint32_t out_addr, uint32_t iq_arg,
                uint32_t atten_arg, uint32_t mode)
{
    uint8_t m = (uint8_t)mode;
    uint8_t iq = (uint8_t)iq_arg;
    uint8_t atten = (uint8_t)atten_arg;
    int8_t res[2];
    uint32_t saved;
    int32_t v;

    REG(0x6000607c) |= 0x800;
    REG(0x6000607c) &= 0xffffefff;
    txcal_debuge_mode();
    SLOT(0x1a8, force_fn)(1, 2, setting & 0xffff);

    if (m == 1) {
        force_fn force = SLOT(0x1a8, force_fn);
        uint32_t r = SLOT(0x1ac, get_force_fn)(1, 1);
        force(1, 1, (uint16_t)(r | 2));
        SLOT(0x1a8, force_fn)(4, 2, 24);
        SLOT(0x1cc, one_fn)(dc_arg);
    } else if (m == 2) {
        SLOT(0x24, one_fn)(1);
        txdc_cal_v70(dc_arg);
    } else {
        SLOT(0x1cc, one_fn)(dc_arg);
    }

    saved = REG(0x60006040);
    v = get_power_atten(iq, (int8_t)atten, 56, 224, 0);
    txiq_cover((uint8_t)v, iq, res);
    txcal_work_mode();

    v = res[0];
    if (v > 15) {
        res[0] = 15;
    } else if (v < -15) {
        res[0] = -15;
    }
    v = res[1];
    if (v > 31) {
        res[1] = 31;
    } else if (v < -31) {
        res[1] = -31;
    }
    *(uint16_t *)out_addr = (uint16_t)((((uint8_t)res[0] & 0x1f) << 6) | ((uint8_t)res[1] & 0x3f));

    REG(0x60006040) = saved;
    if (m == 2) {
        SLOT(0x24, one_fn)(0);
    }
    REG(0x6000607c) |= 0x1000;
}
