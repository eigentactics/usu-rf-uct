/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a rxiq_cover_mg_mp. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint32_t rxiq_set_reg(uint32_t value, uint32_t mode);
extern void rxiq_get_mis(uint32_t scale, uint32_t output_addr, uint32_t verbose);

void rxiq_cover_mg_mp(uint32_t channel, uint32_t mg_address, uint32_t mp_address, uint32_t mode)
{
    uint8_t mis[16];
    uint8_t ch = (uint8_t)channel;
    uint8_t verbose = (uint8_t)mode;
    uint32_t chan_bit = (1u << ch) & 0xffff;
    uint8_t mg = 0, mp = 0;
    uint8_t rounds = 2;

    do {
        int32_t mp_s = (int8_t)mp;
        uint8_t sq = (uint8_t)(((int16_t)mp_s * (int16_t)mp_s + 128) >> 8);

        mg = (uint8_t)rxiq_set_reg((uint32_t)(int32_t)(int8_t)(mg - sq), 1);
        mp = (uint8_t)rxiq_set_reg((uint32_t)mp_s, 0);
        SLOT(0xf0, void (*)(uint32_t, uint32_t))(1, chan_bit);
        rxiq_get_mis(ch, (uint32_t)mis, verbose);
        mg = (uint8_t)(sq + mis[0] + mg);
        mp = (uint8_t)(mp - mis[1]);
        SLOT(0xf4, void (*)(void))();
        rounds--;
    } while (rounds != 0);

    {
        int32_t g = (int8_t)mg, p = (int8_t)mp;
        g = g < -31 ? -31 : g;
        g = g > 31 ? 31 : g;
        p = p < -31 ? -31 : p;
        p = p > 31 ? 31 : p;
        mg = (uint8_t)g;
        mp = (uint8_t)p;
    }
    rxiq_set_reg((uint32_t)(int32_t)(int8_t)mg, 1);
    rxiq_set_reg((uint32_t)(int32_t)(int8_t)mp, 0);
    *(uint8_t *)mg_address = mg;
    *(uint8_t *)mp_address = mp;
}
