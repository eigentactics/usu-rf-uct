/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

typedef void (*test_callback)(void *);
typedef uint16_t alias_u16 __attribute__((__may_alias__));

extern uint8_t short_log_en;
extern uint8_t rx_cal_flag[3];
extern uint32_t wifi_pti_toggle_polling_pti_period;

extern int phy_printf(const char *, ...);
extern void fcc_le_v9_tx(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
                         uint32_t, uint8_t);
extern void fcc_le_v9_tx_syncw(uint32_t, uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t, uint8_t);
extern void bt_bb_tx_cca_set(uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t, uint32_t, uint32_t,
                             uint32_t, uint32_t);
extern void sw_cca_test(uint32_t, uint32_t);
extern void rw_bt_v9_rx_per_ulap(uint32_t, uint32_t, uint32_t, uint32_t);
extern void esp_ble_rx_func(uint32_t, uint32_t, uint32_t);
extern uint32_t ble_chan_trans(uint32_t);
extern void rw_le_v9_adv(void);
extern void rw_le_v9_adv_scan(void);
extern void rw_le_v9_testmode_rx_init(uint32_t, uint32_t, uint32_t);
extern void rw_le_v9_testmode_rx(uint32_t, uint32_t);
extern void rf_rw_v9_le_disable(void);
extern void interrupt_set_wrapper(uint32_t, uint32_t, uint32_t, uint32_t);
extern void interrupt_handler_set_wrapper(uint32_t, test_callback, void *);
extern void interrupt_on_wrapper(uint32_t);
extern void interrupt_off_wrapper(uint32_t);
extern void t1_toggle_refresh_rw_v9(void *);
extern void t1_start_toggle(uint32_t);
extern void wifi_pti_toggle_start(uint32_t, uint32_t, uint32_t);
extern void wifi_pti_toggle_stop(void);
extern void rw_le_v9_adv_service(uint32_t);
extern void rw_le_v9_adv_service_stop(void);
extern void cmd_polling_test(void);
extern void cmd_polling_start(uint32_t);
extern void rw_le_v9_adv_polling(uint32_t);
extern void rw_le_v9_adv_polling_stop(void);
extern void wifi_pti_toggle_service_polling(void *);
extern int cmd_polling_attach(uint32_t, uint32_t, test_callback, void *);
extern int cmd_polling_dettach(uint32_t, uint32_t, test_callback);
extern uint32_t force_coex_timer0_wifi_pti_v2(uint32_t);
extern void rw_le_v9_rx_per_syncw_polling(uint32_t, uint32_t, uint32_t);
extern void rw_le_v9_rx_per_syncw_polling_stop(void);
extern void bt_pll_track_start(void);
extern void rw_le_pq_adv_evt(void);
extern void rw_le_pq_scan_evt(void);
extern void rw_le_pq_testmode_txevt(uint32_t, uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t, uint32_t, uint32_t,
                                    uint32_t);
extern void rw_le_pq_testmode_rxevt(uint32_t, uint32_t, uint32_t, uint32_t,
                                    uint32_t, uint32_t, uint32_t, uint32_t,
                                    uint32_t);
extern void rw_le_pq_conmst_evt(uint32_t, uint32_t, uint32_t, uint32_t);
extern void timer_tb(uint32_t);
extern void bt_dut_test(uint8_t, uint32_t, uint32_t);
extern void ble_xtal_freq_cal(uint32_t, uint16_t, uint32_t);
extern void rx_cal_print_data(void);

uint32_t run_bt_testmode_case(uint32_t command_addr, uint32_t args_addr)
{
    const char *const command = (const char *)(uintptr_t)command_addr;
    const volatile uint32_t *const args =
        (const volatile uint32_t *)(uintptr_t)args_addr;
    int (*volatile compare)(const char *, const char *) = strcmp;

#define MATCH(s) (compare(command, (s)) == 0)
#define W(i) (args[(i)])
#define B(i) (((const volatile uint8_t *)args)[4u * (i)])
#define WORD_AT(a) (*(volatile uint32_t *)(uintptr_t)(a))

    /* Unlike the other matches, this one continues dispatching. */
    if (MATCH("fcc_le_tx")) {
        phy_printf("fcc_le_tx: txpwr=%d,chan=%d,len=%d,data_type=%d,rate=%d,"
                   "tx_num=%d,hoop_en=%d\n",
                   W(0), W(1), W(2), W(3), W(4), W(5), W(6));
        fcc_le_v9_tx(W(0), W(1), W(2), W(3), W(4), W(5), B(6));
    }

    if (MATCH("fcc_le_tx_syncw")) {
        const uint32_t hop = W(7);
        /* short_log_en selects the short format. */
        const char *format = *(const volatile uint8_t *)&short_log_en
            ? "ble_tx:pwr=%d,chan=%d,len=%d,type=%d,syncw=0x%x,rate=%d,"
              "txnum=%d,hoop_en=%d\n"
            : "fcc_le_tx_syncw: txpwr=%d,chan=%d,len=%d,data_type=%d,"
              "syncw=0x%x,rate=%d,tx_num=%d,hoop_en=%d\n";
        phy_printf(format, W(0), W(1), W(2), W(3), W(4), W(5), W(6), hop);
        fcc_le_v9_tx_syncw(W(0), W(1), W(2), W(3), W(4), W(5), W(6), B(7));
    } else if (MATCH("bt_tx_cca_set")) {
        bt_bb_tx_cca_set(W(0), W(1), W(2), W(3), W(4), W(5), W(6), W(7),
                         W(8), W(9));
        phy_printf("TX CCA!\n");
    } else if (MATCH("sw_cca_test")) {
        sw_cca_test(W(0), W(1));
    } else if (MATCH("rw_rx_per")) {
        rw_bt_v9_rx_per_ulap(W(0), W(1), W(2), W(3));
    } else if (MATCH("rw_le_rx_per")) {
        esp_ble_rx_func(W(0), W(1), W(2));
    } else if (MATCH("rw_le_rx_per_chan")) {
        uint32_t channel = ble_chan_trans(W(0));
        esp_ble_rx_func(channel, W(1), W(2));
    } else if (MATCH("le_v9_adv")) {
        rw_le_v9_adv();
        phy_printf("rw le v9 adv ok \n");
    } else if (MATCH("le_v9_adv_scan")) {
        rw_le_v9_adv_scan();
        phy_printf("rw le v9 adv scan ok \n");
    } else if (MATCH("le_rx_bg")) {
        rw_le_v9_testmode_rx_init(W(0), W(1), W(2));
        interrupt_set_wrapper(0, 34, 2, 1);
        interrupt_handler_set_wrapper(2, t1_toggle_refresh_rw_v9, 0);
        interrupt_on_wrapper(2);
        t1_start_toggle(100);
        phy_printf("le rx in background start \n");
    } else if (MATCH("le_rx_bg_stop")) {
        rf_rw_v9_le_disable();
        WORD_AT(UINT32_C(0x60031000)) |= UINT32_C(0x80000000);
        interrupt_off_wrapper(2);
        phy_printf("le rx in background stop \n");
    } else if (MATCH("le_rx")) {
        rw_le_v9_testmode_rx(W(0), W(1));
        phy_printf("le rx stop \n");
    } else if (MATCH("adctrig")) {
        phy_printf("btadctrig done \n");
    } else if (MATCH("wifi_pti_toggle")) {
        phy_printf("wifi pti toggle start!\n");
        wifi_pti_toggle_start(W(0), W(1), W(2));
    } else if (MATCH("wifi_pti_toggle_stop")) {
        phy_printf("wifi pti toggle stop!\n");
        wifi_pti_toggle_stop();
    } else if (MATCH("le_adv_service")) {
        rw_le_v9_adv_service(W(0));
    } else if (MATCH("le_adv_service_stop")) {
        rw_le_v9_adv_service_stop();
    } else if (MATCH("cmd_polling_test")) {
        cmd_polling_test();
        phy_printf("start polling\n");
    } else if (MATCH("cmd_polling_start")) {
        cmd_polling_start(100);
        phy_printf("start polling\n");
    } else if (MATCH("le_adv_polling")) {
        rw_le_v9_adv_polling(W(0));
        phy_printf("le adv\n");
    } else if (MATCH("le_adv_polling_stop")) {
        rw_le_v9_adv_polling_stop();
        phy_printf("le adv stop\n");
    } else if (MATCH("wifi_pti_toggle_polling")) {
        int result;
        phy_printf("%d ", wifi_pti_toggle_polling_pti_period);
        wifi_pti_toggle_polling_pti_period = W(0);
        result = cmd_polling_attach(0, 0, wifi_pti_toggle_service_polling, 0);
        phy_printf("wifi pti toggle %d\n", result);
    } else if (MATCH("wifi_pti_toggle_polling_stop")) {
        int result = cmd_polling_dettach(0, 0, wifi_pti_toggle_service_polling);
        force_coex_timer0_wifi_pti_v2(0);
        phy_printf("wifi pti toggle stop %d\n", result);
    } else if (MATCH("rw_le_rx_per_polling")) {
        rw_le_v9_rx_per_syncw_polling(W(0), W(1), W(2));
    } else if (MATCH("rw_le_rx_per_polling_stop")) {
        rw_le_v9_rx_per_syncw_polling_stop();
    } else if (MATCH("bt_pll_track_start")) {
        bt_pll_track_start();
        phy_printf("bt_pll_track_start\n");
    } else if (MATCH("le_pq_adv")) {
        rw_le_pq_adv_evt();
        phy_printf("le_pq_adv ok \n");
    } else if (MATCH("le_pq_adv_scan")) {
        rw_le_pq_scan_evt();
        phy_printf("le_pq_scan ok \n");
    } else if (MATCH("le_pq_tmd_tx")) {
        rw_le_pq_testmode_txevt(UINT32_C(0x40a1df7c), UINT32_C(0xbc2f),
                               W(0), W(1), W(2), W(3), W(4), W(5), W(6));
        phy_printf("le_pq_tmd_tx ok \n");
    } else if (MATCH("le_pq_tmd_rx")) {
        rw_le_pq_testmode_rxevt(UINT32_C(0x40a1df7c), UINT32_C(0xe02f),
                               W(0), W(1), W(2), W(3), W(4), W(5), W(6));
        phy_printf("le_pq_tmd_rx ok \n");
    } else if (MATCH("le_pq_conm")) {
        rw_le_pq_conmst_evt(W(0), W(1), W(2), W(3));
        phy_printf("le_pq_conm ok \n");
    } else if (MATCH("le_timer")) {
        timer_tb(W(0));
    } else if (MATCH("rd")) {
        phy_printf("0x%x\n", WORD_AT(W(0)));
    } else if (MATCH("wr")) {
        uint32_t addr = W(0);
        WORD_AT(addr) = W(1);
        phy_printf("0x%x\n", WORD_AT(W(0)));
    } else if (MATCH("RdMem")) {
        uint32_t addr = W(0);
        for (;;) {
            uint32_t end = W(0);
            end += W(1);
            if ((int32_t)addr >= (int32_t)end)
                break;
            uint32_t value = WORD_AT(addr);
            addr += 4u;
            phy_printf("0x%x ", value);
        }
        phy_printf("\n");
    } else if (MATCH("bt_dut_test")) {
        bt_dut_test(B(0), W(1), W(2));
        phy_printf("%s %d %d %d\n", command, W(0), W(1), W(2));
    } else if (MATCH("ble_xtal_freq_cal")) {
        rx_cal_flag[1] = 0;
        rx_cal_flag[2] = 0;
        ble_xtal_freq_cal(1, *(const volatile alias_u16 *)args, 1);
        phy_printf("%s %d\n", command, W(0));
    } else if (MATCH("ble_xtal_cal_print")) {
        rx_cal_print_data();
        phy_printf("%s\n", command);
    } else {
        return 0;
    }

#undef WORD_AT
#undef B
#undef W
#undef MATCH
    return 1;
}
