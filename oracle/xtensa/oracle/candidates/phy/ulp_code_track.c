/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_track.o .text.ulp_code_track. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
extern int phy_printf(const char *format, ...);
extern void ulp_ext_code_set(uint32_t init, uint32_t code);

#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef int32_t (*clamp_fn)(int32_t value, int32_t hi, int32_t lo);

void ulp_code_track(uint32_t print)
{
    uint8_t do_print = (uint8_t)print;
    int16_t diff = (int16_t)(*(uint16_t *)&phy_param[148] - *(uint16_t *)&phy_param[710]);
    int32_t step;
    int32_t adj;
    uint16_t code;

    if (diff >= 0)
        step = diff >> 3;
    else
        step = (int16_t)(diff / 6);

    adj = SLOT(40, clamp_fn)(step, 15, -15);
    code = (uint16_t)(phy_param[159] + adj);
    if ((int16_t)code != phy_param[160]) {
        phy_param[160] = (uint8_t)code;
        ulp_ext_code_set(0, (uint8_t)code);
    }
    if (do_print)
        phy_printf("ulp:set=%d,init=%d\n", phy_param[160], phy_param[159]);
}
