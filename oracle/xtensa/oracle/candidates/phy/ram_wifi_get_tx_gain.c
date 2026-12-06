/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_tx_gain.o .text.ram_wifi_get_tx_gain. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t get_tx_gain_value(uint32_t prev, int32_t offset, int32_t power, uint8_t *bb, uint16_t *gain,
                                  int16_t *raw, uint32_t a5, uint32_t a6, uint32_t a7, uint32_t n, uint32_t zero);
extern void dig_gain_check(uint16_t *gain, int16_t *dig);
extern int phy_printf(const char *fmt, ...);

typedef uint32_t (*off_fn)(uint32_t, uint32_t);

/* The retail frame: the three out-values handed to get_tx_gain_value sit at sp+32..38 and the body keeps
 * its loop state in the words from sp+48 on (chained result, negated correction, the byte arguments).
 * The words are kept here in the same place, because they lie right after the out-values in memory. */
struct frame {
    uint16_t gain;          /* sp+32 */
    int16_t dig;            /* sp+34 */
    int16_t raw;            /* sp+36 */
    uint8_t bb;             /* sp+38 */
    uint8_t unused[9];
    volatile uint32_t prev; /* sp+48 */
    volatile int32_t neg;   /* sp+52 */
    volatile uint32_t add;  /* sp+56 */
    volatile uint32_t arg5; /* sp+60 */
    volatile uint32_t trace; /* sp+64 */
    volatile int32_t sub;   /* sp+68 */
    volatile uint32_t arg3; /* sp+72 */
};

/* For each of the 14 rate entries: target power from powers[i] adjusted by the two offsets, through
 * get_tx_gain_value (chained: each call gets the previous call's result), optional digital-gain check,
 * results to dig_out[i], gain_out[i], bb_out[i], and an optional trace line.  Always returns 14. */
uint32_t ram_wifi_get_tx_gain(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3, uint32_t arg4,
                              uint32_t arg5, uint32_t arg6, uint32_t arg7, uint32_t arg8, uint32_t arg9,
                              uint32_t arg10, uint32_t arg11, uint32_t arg12)
{
    const uint8_t *powers = (const uint8_t *)arg2;
    uint8_t *dig_out = (uint8_t *)arg8;
    uint16_t *gain_out = (uint16_t *)arg9;
    uint8_t *bb_out = (uint8_t *)arg10;
    uint16_t corr;
    uint32_t i;
    struct frame f;

    (void)arg11;
    f.trace = (uint8_t)arg12;
    f.arg3 = (uint8_t)arg3;
    f.arg5 = arg5;
    f.add = (uint8_t)arg4;
    corr = (uint16_t)(int8_t)SLOT(0xfc, off_fn)(arg1, (uint8_t)arg0);
    f.neg = (int16_t)(-corr);
    f.prev = 0;
    f.sub = (int8_t)f.arg3;
    for (i = 0; i != 14; i++) {
        int32_t power = (int8_t)f.add + ((int8_t)powers[i] - f.sub);

        f.prev = get_tx_gain_value(f.prev, f.neg, power, &f.bb, &f.gain, &f.raw, f.arg5, arg6, arg7, 18, 0);
        f.dig = (int16_t)((uint16_t)f.raw - corr);
        if (f.dig > 0)
            dig_gain_check(&f.gain, &f.dig);
        dig_out[i] = (uint8_t)f.dig;
        gain_out[i] = f.gain;
        bb_out[i] = f.bb;
        if (f.trace != 0)
            phy_printf("%d,0x%x,0x%x,%d, %d, power=%d, %d\n", i, f.bb, gain_out[i], (int8_t)dig_out[i], f.raw,
                       (int8_t)powers[i], power);
    }
    return 14;
}
