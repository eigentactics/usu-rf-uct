/* Written by a Claude subagent (s3-lane writer batch C, compared result) from the ESP32-S3 retail disassembly of
 * libphy.a phy_rfpll.o .text.wait_rfpll_cal_end. */
#include <stdint.h>

/* result: compared: a2 is written for the return (last write at +0x3 reaches a return unread), although every pinned caller discards a10 (1 call(s)) */
/* external function, prototype not recovered: ets_delay_us */
/* external function, prototype not recovered: phy_printf */
/* external storage, type not recovered: g_phyFuns */
extern void ets_delay_us(uint32_t us);
extern int phy_printf(const char *fmt, ...);
extern uint8_t *g_phyFuns;

typedef uint32_t (*fn5_t)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t wait_rfpll_cal_end(void)
{
    uint8_t i = 0;

    do {
        ets_delay_us(20);
        if ((*(fn5_t *)(g_phyFuns + 0x194))(98, 1, 7, 1, 1) != 0)
            break;
        if (i == 99)
            phy_printf("error: pll_cal exceeds 2ms!!!\n");
        i++;
    } while (i != 100);

    return i;
}
