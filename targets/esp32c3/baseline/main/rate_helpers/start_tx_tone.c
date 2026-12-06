#include <stdint.h>
#include "phy/regs.h"

extern uint32_t start_tx_tone_step(uint8_t, int16_t, uint8_t,
                                   uint8_t, int16_t, uint8_t);

static int16_t scale_tone_arg(uint32_t value, unsigned shift, uint32_t mask)
{
    uint32_t bits = value << shift;
    int32_t signed_value = bits <= (uint32_t)INT32_MAX
                         ? (int32_t)bits
                         : -1 - (int32_t)(UINT32_MAX - bits);

    return (int16_t)((uint32_t)(signed_value / 5) & mask);
}

uint32_t start_tx_tone(uint32_t a0, uint32_t a1, uint32_t a2,
                       uint32_t a3, uint32_t a4, uint32_t a5)
{
    uint32_t reg = *(volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x40u);
    unsigned wide = (reg >> 29) & 1u;
    unsigned shift = wide ? 7u : 5u;
    uint32_t mask = wide ? 0xfffu : 0x3ffu;

    return start_tx_tone_step((uint8_t)a0, scale_tone_arg(a1, shift, mask),
                              (uint8_t)a2, (uint8_t)a3,
                              scale_tone_arg(a4, shift, mask), (uint8_t)a5);
}
