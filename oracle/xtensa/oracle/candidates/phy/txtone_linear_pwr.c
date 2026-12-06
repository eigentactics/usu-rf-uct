/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a txtone_linear_pwr. */
#include <stdint.h>

extern uint32_t get_tone_sar_dout(uint32_t count);
extern void get_sar_sig_ref(uint32_t dout, int16_t *sig, int16_t *ref);

uint32_t txtone_linear_pwr(void)
{
    int16_t pair[2];            /* [0] reference, [1] signal: one frame slot, as in the retail body */
    int16_t sum = 0;
    uint8_t left = 2;

    do {
        uint32_t dout = get_tone_sar_dout(2);
        get_sar_sig_ref(dout, &pair[1], &pair[0]);
        if (pair[0] == 0)
            pair[0] = 1;
        sum = (int16_t)((((int32_t)pair[1] << 10) / pair[0]) + sum);
        left--;
    } while (left != 0);
    return (uint32_t)(int32_t)sum;
}
