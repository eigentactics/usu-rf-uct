/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_get_most_tpw. */
#include <stdint.h>

extern uint8_t phy_param[];
extern uint8_t chip7_phy_init_ctrl[];
extern void ram_get_chan_target_power(uint32_t chan, uint32_t limit, uint32_t out, uint32_t table,
                                      uint32_t mode, uint32_t ctrl, uint32_t extra);

uint32_t phy_get_most_tpw(void)
{
    int8_t power[14];           /* not cleared: the retail body hands the callee its frame slot as is */
    uint8_t *state = &phy_param[0x204];
    uint8_t saved = *state;
    uint8_t most = 0x80;
    uint32_t chan = 1;

    *state = 0;
    do {
        uint32_t i;

        ram_get_chan_target_power(chan, (uint32_t)(int32_t)(int8_t)phy_param[152], (uint32_t)power,
                                  (uint32_t)&phy_param[0xf4], phy_param[0x104],
                                  (uint32_t)chip7_phy_init_ctrl, (uint32_t)&phy_param[0x105]);
        for (i = 0; i < 14; i++) {
            int32_t a = power[i];
            int32_t b = (int8_t)most;
            most = (uint8_t)(a > b ? a : b);
        }
        chan++;
    } while (chan != 15);
    *state = saved;
    return most;
}
