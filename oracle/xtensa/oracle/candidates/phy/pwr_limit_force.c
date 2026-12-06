/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_init.o .text.pwr_limit_force. */
#include <stdint.h>
#include <string.h>

extern uint8_t phy_param[];
extern const uint8_t rodata[];   /* retail .rodata: two 14-byte power-limit tables */

void pwr_limit_force(uint32_t dst_addr)
{
    uint8_t tables[28];
    uint8_t *dst = (uint8_t *)dst_addr + 2;
    int i;

    memcpy(&tables[14], &rodata[0], 14);
    memcpy(&tables[0], &rodata[14], 14);
    for (i = 0; i < 14; i++) {
        const uint8_t *src = (phy_param[525] == 1) ? &tables[0] : &tables[14];
        dst[i] = src[i];
    }
}
