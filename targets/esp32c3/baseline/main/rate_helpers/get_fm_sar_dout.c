#include <stdint.h>

extern uint32_t get_tone_sar_dout(uint32_t);
extern void get_sar_sig_ref(uint32_t, uint32_t, uint32_t);

uint32_t get_fm_sar_dout(uint32_t arg0, uint32_t arg1)
{
    uint32_t tone = get_tone_sar_dout(2u);
    get_sar_sig_ref(tone, arg0, arg1);
    return 0u;
}
