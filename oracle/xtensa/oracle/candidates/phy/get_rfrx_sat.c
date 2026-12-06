/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_rx_cal.o .text.get_rfrx_sat. */
#include <stdint.h>

/* Samples a field of an RX status register 100 times and counts how often it reads 49. */
uint32_t get_rfrx_sat(void)
{
    volatile uint32_t *reg = (volatile uint32_t *)0x6001c08c;
    uint8_t count = 0;
    int i;

    for (i = 0; i < 100; i++) {
        if (((*reg >> 12) & 0x7f) == 49)
            count++;
    }
    return count;
}
