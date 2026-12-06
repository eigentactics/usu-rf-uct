/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_pwdet.o .text.get_sar_sig_ref. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */

void get_sar_sig_ref(uint32_t code, int16_t *sig, int16_t *ref)
{
    uint16_t base = *(const uint16_t *)&phy_param[218];
    uint16_t top = *(const uint16_t *)&phy_param[220];
    uint16_t v = (uint16_t)(code + 50);

    *sig = (v >= base) ? (int16_t)(v - base) : 0;
    *ref = (top >= base) ? (int16_t)(top - base) : 0;
}
