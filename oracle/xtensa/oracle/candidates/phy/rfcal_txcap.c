/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a rfcal_txcap. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern int phy_printf(const char *format, ...);
extern void start_tx_tone_step(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t get_tone_sar_dout(uint32_t count);
extern void stop_tx_tone(uint32_t);
typedef void (*i2c_set_t)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

/* register i of block 107: i==0 -> (1, msb 3, lsb 0), i==1 -> (2, 3, 0), i==2 -> (2, 7, 4) */
static void set_cap_field(uint8_t i, uint32_t value)
{
    i2c_set_t set = SLOT(0x198, i2c_set_t);
    int8_t si = (int8_t)i;

    if (si == 1)
        set(107, 0, 2, 3, 0, value);
    else if (si == 2)
        set(107, 0, (uint32_t)(int32_t)si, 7, 4, value);
    else
        set(107, 0, 1, 3, 0, value);
}

void rfcal_txcap(uint32_t arg0, uint32_t arg1, uint32_t debug, uint32_t output_addr)
{
    uint8_t *out = (uint8_t *)output_addr;
    uint8_t dbg = (uint8_t)debug;
    uint8_t i = 0;
    uint8_t val = 15;

    start_tx_tone_step(1, arg0 & 0xff, arg1 & 0xff, 0, 0, 0);
    for (;;) {
        int32_t best = 0;

        *out = val;
        while ((int8_t)val >= 0) {
            int32_t dout;

            set_cap_field(i, (uint32_t)(int32_t)(int8_t)val);
            dout = (int16_t)get_tone_sar_dout(1);
            if (dbg)
                phy_printf("%d, %d; ", (int32_t)(int8_t)val, dout);
            if (best < dout) {
                *out = val;
                best = dout;
            }
            if (best - dout > 20 && (int32_t)(int8_t)val < (int32_t)*out)
                break;
            val--;
        }
        if (dbg)
            phy_printf("reg_i=%d, indata=%d\n", i, *out);
        set_cap_field(i, *out);
        if (i == 2)
            break;
        i++;
        val = (i == 2) ? 7 : 15;
        out++;
    }
    stop_tx_tone(1);
}
