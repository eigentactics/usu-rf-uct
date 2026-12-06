/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t adv_end;
extern uint32_t adv_rsp_flag;
extern uint32_t evt_refresh_ind_v9;

extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_get_rxdone(uint32_t);
extern void rw_ble_pq_get_ScanA(uint32_t, uint32_t, uint32_t *);
extern void rw_ble_write_buf(uint32_t, const uint32_t *, uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define VOL32(obj)  (*(volatile uint32_t *)&(obj))

uint32_t rw_le_pq_adv_evt_refresh(uint32_t, uint32_t);

/*
 * The original entry point reads the incoming a2 when the refresh bit
 * is set, even though its public prototype names only a0 and a1.
 * Forward all three registers before a C prologue can reuse a2.
 */
__asm__(
    ".pushsection .text.rw_le_pq_adv_evt_refresh,\"ax\",@progbits\n"
    ".p2align 1\n"
    ".globl rw_le_pq_adv_evt_refresh\n"
    ".type rw_le_pq_adv_evt_refresh,@function\n"
    "rw_le_pq_adv_evt_refresh:\n"
    "    tail rw_le_pq_adv_evt_refresh_impl\n"
    ".size rw_le_pq_adv_evt_refresh, .-rw_le_pq_adv_evt_refresh\n"
    ".popsection\n"
);

static uint32_t rw_le_pq_adv_evt_refresh_impl(uint32_t, uint32_t, uint32_t)
    __asm__("rw_le_pq_adv_evt_refresh_impl") __attribute__((used, noinline));

static uint32_t
rw_le_pq_adv_evt_refresh_impl(uint32_t control_addr, uint32_t clear_tx_bits,
                              uint32_t advance_channel)
{
    uint32_t scan_addr[2];
    uint32_t response[5] = {0};

    VOL32(adv_end) = 0;
    if (REG32(0x60031014u) & 0x20u) {
        REG32(0x60031018u) |= 0x20u;
        REG32(control_addr) &= ~UINT32_C(0x38);

        if (VOL32(adv_rsp_flag) != 0)
            VOL32(adv_end) = 1;

        if (clear_tx_bits != 0) {
            REG32(0x3fcd0300u) &= ~UINT32_C(0x8000);
            REG32(0x3fcd0320u) &= ~UINT32_C(0x8000);
        }

        VOL32(evt_refresh_ind_v9) = 1;
        uint32_t start = (rw_le_v9_get_clkn() + 2u) & 0x0ffffffeu;

        if (advance_channel == 1) {
            uint32_t channel = (REG32(0x3fcd0214u) >> 16) & 0x3fu;
            channel = channel == 39u ? 37u : channel + 1u;
            uint32_t old = REG32(0x3fcd0214u);
            REG32(0x3fcd0214u) =
                (old & 0xffc0ffffu) | ((channel & 0x3fu) << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, start);
        rw_le_v9_kick_start(0);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02c0u) != 0) {
        rw_ble_pq_get_ScanA(0x3fcd02c0u, 0x3fcd0b00u, scan_addr);
        uint32_t high = scan_addr[1];
        VOL32(adv_rsp_flag) = 0;

        if (high == 0x0000e02fu && scan_addr[0] == 0x40a1df7cu) {
            response[0] = 0x40a1df7cu;
            response[1] = high;
            rw_ble_write_buf(0x3fcd0440u, response, 2);
            VOL32(adv_rsp_flag) = 1;
            REG32(0x60031018u) |= 2u;
        }

        (void)rw_le_v9_set_rxundone(0x3fcd02c0u);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02e0u) != 0)
        return rw_le_v9_set_rxundone(0x3fcd02e0u);

    return 0;
}
