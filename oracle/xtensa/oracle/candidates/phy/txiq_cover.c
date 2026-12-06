/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_tx_cal.o .text.txiq_cover. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t txiq_set_reg(int32_t value, uint32_t selector);
extern void txiq_get_mis_pwr(uint32_t mode, uint32_t gain, int32_t parameter, uint16_t *first_out,
                             uint16_t *second_out);

void txiq_cover(uint32_t setting, uint32_t parameter, uint32_t output)
{
    int8_t *out = (int8_t *)output;
    uint8_t set = (uint8_t)setting;
    int32_t param = (int16_t)parameter;
    int32_t gain = (int8_t)(set - 12);
    uint8_t amp = 0, phase = 0;
    uint8_t sum_amp = 0, sum_phase = 0;
    uint16_t pwr[2];
    uint8_t i;

    if (gain < 0)
        gain = 0;

    for (i = 0; i != 7; i++) {
        int32_t a, b, den, amp_err, phase_err;
        uint8_t amp_byte;

        amp = (uint8_t)txiq_set_reg((int8_t)amp, 1);
        phase = (uint8_t)txiq_set_reg((int8_t)phase, 0);

        txiq_get_mis_pwr(1, gain, param, &pwr[1], &pwr[0]);
        a = (int16_t)pwr[0];
        b = (int16_t)pwr[1];
        den = a < b ? a : b;
        if (den == 0)
            den = 1;
        out[0] = (int8_t)((((a - b) << 11) / den + 16) >> 5);

        txiq_get_mis_pwr(0, set, param, &pwr[1], &pwr[0]);
        den = (int16_t)(pwr[1] + pwr[0]);
        if (den == 0)
            den = 1;
        phase_err = (((int16_t)pwr[1] - (int16_t)pwr[0]) << 12) / den + 16;
        phase_err >>= 5;
        out[1] = (int8_t)phase_err;

        amp_byte = (uint8_t)out[0];
        if (i < 3) {
            amp = (uint8_t)(amp - amp_byte);
            phase = (uint8_t)(phase - phase_err);
            continue;
        }

        sum_phase = (uint8_t)(phase_err + sum_phase);
        sum_amp = (uint8_t)(amp_byte + sum_amp);
        amp_err = SLOT(0xec, int32_t (*)(int32_t))((int8_t)amp_byte);
        if (amp_err < 2 && SLOT(0xec, int32_t (*)(int32_t))(out[1]) < 2)
            break;
        if (i == 6) {
            amp = (uint8_t)(amp - (((int8_t)sum_amp + 2) >> 2));
            phase = (uint8_t)(phase - (((int8_t)sum_phase + 2) >> 2));
        }
    }

    txiq_set_reg((int8_t)amp, 1);
    txiq_set_reg((int8_t)phase, 0);
    out[0] = (int8_t)amp;
    out[1] = (int8_t)phase;
}
