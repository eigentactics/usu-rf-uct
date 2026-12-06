/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly does not include the contents of its local data objects.
 * At link time, bind the seven rwble_isr_* data symbols below to the exact
 * original objects identified in the comments. Do not substitute guessed
 * strings: those bytes are observable by ets_printf and the assert handlers.
 *
 * The normal exit does not set a0, so this implementation uses a void ISR
 * interface rather than treating the residual register value as a C result.
 */
extern const char rwble_isr_assert_file[] __asm__("w59_rwble_LC0"); /* .LC0 */
extern const char rwble_isr_fmt1[] __asm__("w59_rwble_LANCHOR1"); /* .LANCHOR1 */
extern const char rwble_isr_fmt2[] __asm__("w59_rwble_LANCHOR2"); /* .LANCHOR2 */
extern const char rwble_isr_fmt3[] __asm__("w59_rwble_LANCHOR3"); /* .LANCHOR3 */
extern const char rwble_isr_fmt4[] __asm__("w59_rwble_LANCHOR4"); /* .LANCHOR4 */
extern const char rwble_isr_fmt5[] __asm__("w59_rwble_LANCHOR5"); /* .LANCHOR5 */
extern const char rwble_isr_fmt6[] __asm__("w59_rwble_LANCHOR6"); /* .LANCHOR6 */

extern volatile uint8_t sdk_cfg_priv_opts[];
extern volatile int32_t g_bt_plf_log_level;

extern int ets_printf(const char *, ...);
extern void r_ble_log_internal_x1(uint32_t, uint32_t);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_rwip_isr(uint32_t);
extern uint32_t r_rwble_isr_hw_fixed(uint32_t);
extern void r_emi_em_base_reg_show(void);
extern void r_emi_base_reg_lut_show(void);
extern void r_sch_prog_tx_isr(uint8_t);
extern void r_sch_prog_rx_isr(uint8_t);
extern void r_lld_update_rxbuf_isr(void);
extern void r_sch_prog_skip_isr(uint8_t);
extern void r_sch_prog_end_isr_hack(uint8_t);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define BLE_STATUS   MMIO32(0x60031010u)
#define BLE_ACK      MMIO32(0x60031018u)
#define BLE_DBG_SEL  MMIO32(0x60031050u)
#define BLE_DBG_DATA MMIO32(0x60031054u)
#define BLE_HW_ERR   MMIO32(0x60031060u)
#define BLE_IRQ_CTL  MMIO32(0x600312d8u)

void r_rwble_isr_hack(void)
{
    if (sdk_cfg_priv_opts[69] != 0) {
        uint32_t status = BLE_STATUS;

        if ((status & 0x00400000u) != 0) {
            r_ble_log_internal_x1(0x602d006fu, status);
            BLE_IRQ_CTL |= 0x80000000u;
            BLE_ACK = 0x007fffffu;

            if ((status & 0x001fffffu) != 1u) {
                r_assert_err(0, rwble_isr_assert_file, 422);
            } else if (g_bt_plf_log_level > 1) {
                ets_printf(rwble_isr_fmt1);
            }
        }

        if ((status & 0x00200000u) != 0) {
            uint32_t first = BLE_IRQ_CTL;
            uint32_t second = BLE_IRQ_CTL;
            uint32_t field0 = (first >> 5) & 31u;
            uint32_t field1 = (second >> 1) & 15u;

            r_ble_log_internal_x2(0x602d0070u, status,
                                  (field1 << 8) | field0);
            BLE_ACK |= 0x00200000u;
            if (g_bt_plf_log_level > 1)
                ets_printf(rwble_isr_fmt2, field0, field1);
        }
    }

    for (;;) {
        uint32_t pending;

        if (sdk_cfg_priv_opts[69] != 0) {
            uint32_t control = BLE_IRQ_CTL;

            pending = (control >> 10) & 0x001fffffu;
            if (((control >> 5) & 31u) == 0) {
                uint32_t current_control = BLE_IRQ_CTL;
                uint32_t status = BLE_STATUS;

                r_ble_log_internal_x3(0x204d0071u, current_control,
                                      status, 0);
                return;
            }

            BLE_IRQ_CTL |= 1u;
            if (pending == 0) {
                uint32_t current_control = BLE_IRQ_CTL;
                uint32_t status = BLE_STATUS;

                r_ble_log_internal_x3(0x204d0072u, current_control,
                                      status, 0);
                continue;
            }
        } else {
            pending = BLE_STATUS;
            if (pending == 0)
                return;
        }

        if ((pending & 0x00081e89u) != 0)
            r_rwip_isr(pending);

        if ((pending & 0x100u) != 0) {
            BLE_ACK = 0x100u;
            r_ble_log_internal_x2(0x802d0073u, pending, BLE_HW_ERR);

            if (r_rwble_isr_hw_fixed(BLE_HW_ERR) != 0) {
                int32_t log_level;
                uint32_t first;

                BLE_DBG_SEL = 0x83828180u;
                log_level = g_bt_plf_log_level;
                first = BLE_DBG_DATA;
                BLE_DBG_SEL = 0x838295a8u;

                if (log_level > 0) {
                    uint32_t second = BLE_DBG_DATA;

                    ets_printf(rwble_isr_fmt3, first, second);
                    if (g_bt_plf_log_level > 0) {
                        uint32_t d0 = MMIO32(0x6001106cu);
                        uint32_t d1 = MMIO32(0x60011070u);
                        uint32_t d2 = MMIO32(0x60011074u);
                        uint32_t d3 = MMIO32(0x60011078u);
                        uint32_t d4 = MMIO32(0x6001107cu);
                        uint32_t d5 = MMIO32(0x60011080u);

                        ets_printf(rwble_isr_fmt4, d0, d1, d2,
                                   d3, d4, d5);
                    }
                }

                if ((BLE_HW_ERR & 0x00200000u) != 0) {
                    if (g_bt_plf_log_level > 0)
                        ets_printf(rwble_isr_fmt5,
                                   MMIO32(0x600312ccu) & 0x3fffu);
                    r_emi_em_base_reg_show();
                    r_emi_base_reg_lut_show();
                }

                if ((BLE_HW_ERR & 0x00400000u) != 0 &&
                    g_bt_plf_log_level > 0) {
                    ets_printf(rwble_isr_fmt6, MMIO32(0x600312dcu));
                }

                r_assert_param(BLE_HW_ERR, 0, rwble_isr_assert_file, 507);
            }
        }

        if ((pending & 0x02u) != 0) {
            BLE_ACK = 0x02u;
            r_sch_prog_tx_isr(255);
        }
        if ((pending & 0x04u) != 0) {
            BLE_ACK = 0x04u;
            r_sch_prog_rx_isr(255);
        }
        if ((pending & 0x00040000u) != 0) {
            BLE_ACK |= 0x00040000u;
            r_lld_update_rxbuf_isr();
        }
        if ((pending & 0x40u) != 0) {
            BLE_ACK = 0x40u;
            r_sch_prog_skip_isr(255);
        }
        if ((pending & 0x20u) != 0) {
            BLE_ACK = 0x20u;
            r_sch_prog_end_isr_hack(255);
        }

        r_ble_log_internal_x1(0x204d0074u, pending);
    }
}
