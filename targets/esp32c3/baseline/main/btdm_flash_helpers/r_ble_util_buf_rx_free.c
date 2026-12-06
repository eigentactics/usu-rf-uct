/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uintptr_t rv32_word;
typedef rv32_word (*rv32_callback)(rv32_word);

struct osi_rx_slots {
    uint32_t reserved_00[5];
    rv32_callback slot_20;
    rv32_callback slot_24;
    uint32_t reserved_28[24];
    rv32_callback slot_124;
};

_Static_assert(sizeof(rv32_word) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct osi_rx_slots, slot_20) == 20, "OSI slot 20");
_Static_assert(offsetof(struct osi_rx_slots, slot_24) == 24, "OSI slot 24");
_Static_assert(offsetof(struct osi_rx_slots, slot_124) == 124, "OSI slot 124");

extern const struct osi_rx_slots *volatile r_osi_funcs_p;
extern rv32_word volatile p_ble_util_buf_env;

extern rv32_word r_emi_get_mem_addr_by_offset(rv32_word offset);
extern void r_co_list_push_back(rv32_word list, rv32_word node);
extern rv32_word r_lld_rxdesc_check_hack(rv32_word arg);
extern rv32_word r_ble_log_internal_x2(rv32_word tag, rv32_word buffer,
                                      rv32_word offset);

extern void r_assert_param(uint32_t param0, uint32_t param1, const char *file, int line);
/* "ble_util_buf.c", .LC0 of ble_util_buf.o, exported by the archive rewrite. */
extern const char ble_util_buf_file[] __asm__("w59_ble_util_buf_LC0");
rv32_word r_ble_util_buf_rx_free(rv32_word offset, rv32_word buffer)
{
    const uint32_t delta = (uint32_t)offset - UINT32_C(0x7805);
    const uint32_t index = (uint8_t)(delta >> 10);
    if (index > 8u)
        r_assert_param(index, offset, ble_util_buf_file, 291);
    const rv32_word mapped = r_emi_get_mem_addr_by_offset(offset);

    if (mapped == buffer) {
        (void)r_osi_funcs_p->slot_20(mapped);

        const rv32_word env = p_ble_util_buf_env;
        r_co_list_push_back(env + 8u, env + (index + 24u) * 8u);

        /* The check's result in a0 is passed through to slot 24. */
        const rv32_word check = r_lld_rxdesc_check_hack(0);
        (void)r_osi_funcs_p->slot_24(check);
    } else {
        rv32_word addr = buffer;
        if (addr == 0)
            addr = r_emi_get_mem_addr_by_offset(offset);
        (void)r_osi_funcs_p->slot_124(addr - 5u);
    }

    return r_ble_log_internal_x2(UINT32_C(0x20480068), buffer, offset);
}
