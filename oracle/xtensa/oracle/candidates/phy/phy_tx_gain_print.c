/* Written by a Claude subagent (s3-lane writer batch A) from the ESP32-S3 retail disassembly of
 * libphy.a phy_debug.o .text.phy_tx_gain_print. */
#include <stdint.h>

/* external function, prototype not recovered: phy_printf */
extern int phy_printf(const char *fmt, ...);
/* external storage, type not recovered: phy_param */
extern uint8_t phy_param[];

void phy_tx_gain_print(void)
{
    int i;

    phy_printf("wifi_init_power:");
    for (i = 0; i < 14; i++)
        phy_printf("%d,", (int)(int8_t)phy_param[244 + i]);

    phy_printf("\nwifi_pagain:");
    for (i = 0; i < 14; i++)
        phy_printf("0x%x,", (unsigned)phy_param[0x1e4 + i]);

    phy_printf("\nwifi_bbgain:");
    for (i = 0; i < 14; i++)
        phy_printf("0x%x,", (unsigned)*(uint16_t *)(phy_param + 0x1c8 + 2 * i));

    phy_printf("\nwifi_diggain:");
    for (i = 0; i < 14; i++)
        phy_printf("%d,", (int)(int8_t)phy_param[0x1ba + i]);

    phy_printf("\nwifi_correct_power:%d\n", (int)(int8_t)phy_param[0x1fb]);

    phy_printf("bt_pagain:");
    for (i = 0; i < 16; i++)
        phy_printf("0x%x,", (unsigned)phy_param[0x19a + i]);

    phy_printf("\nbt_diggain:");
    for (i = 0; i < 16; i++)
        phy_printf("%d,", (int)(int8_t)phy_param[0x1aa + i]);

    phy_printf("\nbt_correct_power:%d\n", (int)(int8_t)phy_param[0x1fc]);
}
