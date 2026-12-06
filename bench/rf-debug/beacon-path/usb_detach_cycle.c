/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Detach the C3 USB-Serial-JTAG from the host for 20 s, reattach for 20 s, repeat.
 * Detach: take over the pad pulls, drop the D+ pull-up (the host sees an unplug),
 * then disable the pads.  Reattach: re-enable the pads and hand the pulls back. */
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/soc.h"
#include "soc/usb_serial_jtag_reg.h"
static void pad_task(void *arg)
{
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(20000));
        REG_SET_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_PAD_PULL_OVERRIDE);
        REG_CLR_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_DP_PULLUP);
        REG_CLR_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_USB_PAD_ENABLE);
        vTaskDelay(pdMS_TO_TICKS(20000));
        REG_SET_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_USB_PAD_ENABLE);
        REG_SET_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_DP_PULLUP);
        REG_CLR_BIT(USB_SERIAL_JTAG_CONF0_REG, USB_SERIAL_JTAG_PAD_PULL_OVERRIDE);
    }
}
void padcycle_start(void) { xTaskCreate(pad_task, "padcyc", 2048, NULL, 2, NULL); }
