/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef int32_t log_level_word __attribute__((__may_alias__));

uint32_t rw_em_show(void)
{
    /*
     * The original leaves a0 unchanged if logging is disabled on entry.
     * Capture that ABI register before making any calls.
     */
    register uint32_t entry_a0 __asm__("a0");
    __asm__ volatile ("" : "=r"(entry_a0) : : "memory");
    uint32_t result = entry_a0;

    static const int ranges[][2] = {
        {0x0000, 0x0100},
        {0x0100, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0128},
        {0x0128, 0x0148},
        {0x0148, 0xcc00},
        {0x0400, 0x0838},
        {0x0c00, 0x0c60},
        {0x0c60, 0x0e68},
        {0x1000, 0x10c8},
        {0x1400, 0x18ec},
        {0x1c00, 0x1e1c},
        {0x2000, 0x22ee},
        {0x2400, 0x7400},
        {0x7400, 0x7466},
        {0x7800, 0x9c00},
        {0x9c00, 0xcc00},
    };
    /* Retail prints each range with its own text (arch_main.o .LC2..LC18); the three
       RF SW and three RF HW SPI ranges share one string each. */
    static const char *const formats[] = {
        "EM_ET_OFFSET: 0x%08x, EM_ET_END: 0x%08x\n",
        "EM_FT_OFFSET: 0x%08x, EM_FT_END: 0x%08x\n",
        "EM_RF_SW_SPI_OFFSET: 0x%08x, EM_RF_SW_SPI_END: 0x%08x\n",
        "EM_RF_SW_SPI_OFFSET: 0x%08x, EM_RF_SW_SPI_END: 0x%08x\n",
        "EM_RF_SW_SPI_OFFSET: 0x%08x, EM_RF_SW_SPI_END: 0x%08x\n",
        "EM_RF_HW_SPI_OFFSET: 0x%08x, EM_RF_HW_SPI_END: 0x%08x\n",
        "EM_RF_HW_SPI_OFFSET: 0x%08x, EM_RF_HW_SPI_END: 0x%08x\n",
        "EM_RF_HW_SPI_OFFSET: 0x%08x, EM_RF_HW_SPI_END: 0x%08x\n",
        "EM_ENC_OFFSET: 0x%08x, EM_ENC_END: 0x%08x\n",
        "EM_BLE_OFFSET: 0x%08x, EM_BLE_END: 0x%08x\n",
        "EM_BLE_CS_OFFSET: 0x%08x, EM_BLE_CS_END: 0x%08x\n",
        "EM_BLE_WL_OFFSET: 0x%08x, EM_BLE_WL_END: 0x%08x\n",
        "EM_BLE_RAL_OFFSET: 0x%08x, EM_BLE_RAL_END: 0x%08x\n",
        "EM_BLE_RX_DESC_OFFSET: 0x%08x, EM_BLE_RX_DESC_END: 0x%08x\n",
        "EM_BLE_TX_DESC_OFFSET: 0x%08x, EM_BLE_TX_DESC_END: 0x%08x\n",
        "EM_BLE_LLCPTXBUF_OFFSET: 0x%08x, EM_BLE_LLCPTXBUF_END: 0x%08x\n",
        "EM_BLE_ADVEXTHDRTXBUF_OFFSET: 0x%08x, EM_BLE_ADVEXTHDRTXBUF_END: 0x%08x\n",
        "EM_BLE_ADVDATATXBUF_OFFSET: 0x%08x, EM_BLE_ADVDATATXBUF_END: 0x%08x\n",
        "EM_BLE_AUXCONNECTREQTXBUF_OFFSET: 0x%08x, EM_BLE_AUXCONNECTREQTXBUF_END: 0x%08x\n",
        "EM_BLE_DATARXBUF_OFFSET: 0x%08x, EM_BLE_DATARXBUF_END: 0x%08x\n",
        "EM_BLE_ACLTXBUF_OFFSET: 0x%08x, EM_BLE_ACLTXBUF_END: 0x%08x\n",
    };
    const volatile log_level_word *const level =
        (const volatile log_level_word *)(const void *)g_bt_plf_log_level;

    for (unsigned int i = 0; i < sizeof ranges / sizeof ranges[0]; ++i) {
        if (*level <= 2)
            break;
        result = (uint32_t)ets_printf(formats[i], ranges[i][0], ranges[i][1]);
    }

    return result;
}
