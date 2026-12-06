/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.ram_get_chan_target_power. */
#include <stdint.h>

extern uint8_t rodata[];   /* retail static storage: .rodata; bytes 0..3 are the default limits */
extern void ram_get_rate_fcc_index(uint32_t chan, uint8_t *limits, uint32_t arg5, uint32_t arg6);

void ram_get_chan_target_power(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3,
                               uint32_t arg4, uint32_t arg5, uint32_t arg6)
{
    int8_t *out = (int8_t *)arg2;
    const int8_t *in = (const int8_t *)arg3;
    uint8_t limits[4];
    int32_t cap;
    uint32_t i;

    limits[0] = rodata[0];
    limits[1] = rodata[1];
    limits[2] = rodata[2];
    limits[3] = rodata[3];
    if ((uint8_t)arg4 == 1) {
        ram_get_rate_fcc_index((uint8_t)arg0, limits, arg5, arg6);
    }
    cap = (int8_t)arg1;
    for (i = 0; i < 14; i++) {
        int32_t limit;
        int8_t v = in[i];

        out[i] = v;
        if (i < 2) {
            limit = limits[0];
        } else if ((uint8_t)i < 6) {
            limit = limits[1];
        } else if ((uint8_t)i <= 9) {
            limit = limits[2];
        } else {
            limit = limits[3];
        }
        if (v > limit) {
            out[i] = (int8_t)limit;
        }
        if (out[i] > cap) {
            out[i] = (int8_t)cap;
        }
    }
}
