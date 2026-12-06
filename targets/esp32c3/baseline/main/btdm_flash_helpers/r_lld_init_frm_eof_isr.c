/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* .LANCHOR2 (the g_initor_evt_end_abort byte) and .LC0 (the source file
   name) of lld_init.o, exported by the archive rewrite. */
extern volatile uint8_t lld_init_eof_anchor2 __asm__("w59_lld_init_LANCHOR2");
extern const char lld_init_eof_lc0[] __asm__("w59_lld_init_LC0");

extern uint8_t *volatile *volatile lld_init_env;

/* RV32 ABI declarations: word returns preserve the original value in a0. */
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_sch_arb_remove(void *event, uint32_t flag);
extern void r_lld_init_process_pkt_rx(uint32_t index);
extern uint32_t r_lld_init_process_pkt_tx(uint32_t index);
extern uint32_t r_lld_init_sched(uint32_t index, uint32_t arg1, uint32_t arg2);
extern uint32_t r_lld_rxdesc_check_hack(uint32_t context);
extern void r_lld_rxdesc_free(uint32_t descriptor);
extern uint32_t r_lld_init_end(uint32_t incoming_a0);
extern uint32_t r_assert_param(uint32_t index, uintptr_t env,
                               const char *file, uint32_t line);

uint32_t r_lld_init_frm_eof_isr(uint32_t index, uint32_t arg1, uint32_t arg2)
{
    uint8_t *volatile *env = lld_init_env;
    lld_init_eof_anchor2 = (uint8_t)arg2;

    uint32_t slot_offset = index << 2;
    volatile uint8_t *event;

    if (env == 0 ||
        (event = *(uint8_t *volatile *)((uintptr_t)env + slot_offset)) == 0) {
        return r_assert_param(index, (uintptr_t)env, lld_init_eof_lc0, 1268u);
    }

    uint32_t context = event[82];
    uint32_t context_offset = 90u * context;
    uintptr_t base = r_emi_get_mem_addr_by_offset(1024u);
    uint16_t header = *(volatile uint16_t *)(base + context_offset);

    r_ble_log_internal_x1(0x40420127u,
                          (context << 16) | ((uint32_t)header & 31u));

    uint8_t state = event[49];
    event[49] = 0;

    if (state == 2u) {
        uint32_t descriptor;
        while ((descriptor = r_lld_rxdesc_check_hack(context)) != 0u) {
            r_lld_rxdesc_free(descriptor);
        }
        return r_lld_init_end(0u);
    }

    r_sch_arb_remove((void *)event, 1u);

    uint32_t control_offset = context_offset + 24u;
    base = r_emi_get_mem_addr_by_offset(1024u);
    uint16_t control = *(volatile uint16_t *)(base + control_offset);

    if ((control & 0x0400u) != 0u) {
        base = r_emi_get_mem_addr_by_offset(1024u);
        control = *(volatile uint16_t *)(base + control_offset);

        base = r_emi_get_mem_addr_by_offset(1024u);
        *(volatile uint16_t *)(base + control_offset) =
            (uint16_t)(control & 0xfbffu);
        event[61] = 0;
    }

    r_lld_init_process_pkt_rx(index);
    uint32_t tx_a0 = r_lld_init_process_pkt_tx(index);

    env = lld_init_env;
    if (env != 0 &&
        *(uint8_t *volatile *)((uintptr_t)env + slot_offset) != 0) {
        return r_lld_init_sched(index, arg1, arg2);
    }

    return tx_a0;
}
