/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>
#ifdef __riscv

#endif /* __riscv */
extern uint8_t *our_instances_ptr;
extern void hal_mac_tx_set_cca(uint32_t, uint32_t);
extern void ets_delay_us(uint32_t);
extern uint32_t hal_mac_is_txq_valid(uint32_t);
extern void hal_mac_set_txq_invalid(uint32_t);
extern void hal_mac_txq_disable(uint32_t);
extern void lmacDiscardFrameExchangeSequence(void *);

#ifndef __riscv
void lmacDisableTransmit(uint8_t queue)
#else /* __riscv */
/*
 * Both CCA calls leave a1 untouched: the first forwards the incoming
 * register value, and the second forwards what the invalidation call
 * leaves there. Use basic asm to preserve that behavior.
 */
__attribute__((naked))
void lmacDisableTransmit(uint8_t queue __attribute__((unused)))
#endif /* __riscv */
{
#ifndef __riscv
    uint8_t *inst = our_instances_ptr;
    hal_mac_tx_set_cca(3, 0);
    ets_delay_us(16);
    uint32_t valid = hal_mac_is_txq_valid(queue);
    hal_mac_set_txq_invalid(queue);
    hal_mac_tx_set_cca(0, 0);
    uint8_t *ac = inst + (uint32_t)queue * 40u;
    if (valid != 0) {
        hal_mac_txq_disable(queue);
        ac[18] = 6;
        if (*(void *volatile *)ac != 0)
            lmacDiscardFrameExchangeSequence(ac);
    } else {
        uint8_t *eb = *(uint8_t *volatile *)ac;
        if (eb != 0) {
            uint32_t *desc = *(uint32_t *volatile *)(eb + 44);
            desc[0] |= 0x20000u;
        }
    }
#else /* __riscv */
    __asm__ volatile (
        "addi sp, sp, -16\n\t"
        "sw ra, 12(sp)\n\t"
        "sw s0, 8(sp)\n\t"
        "sw s1, 4(sp)\n\t"
        "sw s2, 0(sp)\n\t"
        "mv s0, a0\n\t"
        "lui t0, %hi(our_instances_ptr)\n\t"
        "lw s1, %lo(our_instances_ptr)(t0)\n\t"
        "li a0, 3\n\t"
        "call hal_mac_tx_set_cca\n\t"
        "li a0, 16\n\t"
        "call ets_delay_us\n\t"
        "mv a0, s0\n\t"
        "call hal_mac_is_txq_valid\n\t"
        "mv s2, a0\n\t"
        "mv a0, s0\n\t"
        "call hal_mac_set_txq_invalid\n\t"
        "li a0, 0\n\t"
        "call hal_mac_tx_set_cca\n\t"
        "beqz s2, 1f\n\t"

        "mv a0, s0\n\t"
        "call hal_mac_txq_disable\n\t"
        "li t0, 40\n\t"
        "mul t0, s0, t0\n\t"
        "add a0, s1, t0\n\t"
        "li t0, 6\n\t"
        "sb t0, 18(a0)\n\t"
        "lw t0, 0(a0)\n\t"
        "beqz t0, 2f\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "lw s1, 4(sp)\n\t"
        "lw s2, 0(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "tail lmacDiscardFrameExchangeSequence\n\t"

        "1:\n\t"
        "li t0, 40\n\t"
        "mul t0, s0, t0\n\t"
        "add t0, s1, t0\n\t"
        "lw t0, 0(t0)\n\t"
        "beqz t0, 2f\n\t"
        "lw t0, 44(t0)\n\t"
        "lw t1, 0(t0)\n\t"
        "li t2, 0x20000\n\t"
        "or t1, t1, t2\n\t"
        "sw t1, 0(t0)\n\t"

        "2:\n\t"
        "lw ra, 12(sp)\n\t"
        "lw s0, 8(sp)\n\t"
        "lw s1, 4(sp)\n\t"
        "lw s2, 0(sp)\n\t"
        "addi sp, sp, 16\n\t"
        "ret\n\t"
    );
#endif /* __riscv */
}
