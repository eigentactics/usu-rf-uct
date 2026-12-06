/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 ABI declarations. The uint32_t results on the three exit
 * callees capture a0, which the original callback leaves unchanged on exit.
 */
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_lld_con_set_tx_power(uint32_t link, uint32_t power);
extern void r_lld_conn_dynamic_pti_process_hack(uint32_t link);
extern void r_bt_rma_get_ant_by_act(uint32_t power, uint32_t link,
                                    uint8_t *ant7, uint8_t *ant6);
extern uint32_t r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_lld_con_frm_cbk(void);
extern uint32_t r_sch_prog_push(void *params);
extern uint32_t r_lld_instant_proc_end(uint32_t link);

/* Override with the archive's exact .LC0 string if needed on assertion paths. */
#ifndef LLD_CON_ASSERT_FILE
#define LLD_CON_ASSERT_FILE "lld_con.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define CTX8(p, off)  (*(volatile uint8_t *)((p) + (off)))
#define CTX16(p, off) (*(volatile alias_u16 *)((p) + (off)))
#define CTX32(p, off) (*(volatile alias_u32 *)((p) + (off)))

struct prog_params {
    void (*callback)(void);
    uint32_t from_4;
    uint32_t from_8;
    uint32_t from_16;
    uint32_t link_word;
    uint8_t from_22;
    uint8_t zero_21;
    uint16_t flags;
    uint8_t link_byte;
    uint8_t zero_25;
    uint8_t zero_26;
    uint8_t reserved_27;
    uint8_t zero_28;
};

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct prog_params, from_4) == 4, "callback layout");
_Static_assert(offsetof(struct prog_params, link_word) == 16, "link layout");
_Static_assert(offsetof(struct prog_params, flags) == 22, "flags layout");
_Static_assert(offsetof(struct prog_params, zero_28) == 28, "parameter layout");

static volatile alias_u16 *em_halfword(uint32_t offset)
{
    return (volatile alias_u16 *)(r_emi_get_mem_addr_by_offset(1024u) + offset);
}

static void em_write(uint32_t offset, uint16_t value)
{
    *em_halfword(offset) = value;
}

/* The read and the write each perform their own external address lookup. */
static void em_update(uint32_t offset, uint32_t clear, uint32_t bits)
{
    uint16_t old = *em_halfword(offset);
    em_write(offset, (uint16_t)((old & ~clear) | bits));
}

static void check_field(uint32_t outside_bits, uint32_t line)
{
    if (outside_bits != 0u)
        (void)r_assert_err(0u, LLD_CON_ASSERT_FILE, line);
}

uint32_t r_lld_con_evt_start_cbk(void *context)
{
    volatile uint8_t *p = context;
    if (p == NULL)
        return r_assert_err(0u, LLD_CON_ASSERT_FILE, 3321u);

    uint32_t link = CTX8(p, 142);
    uint32_t em = 90u * link;

    volatile alias_u16 *first_control = em_halfword(em);
    uint16_t advance = CTX16(p, 126);
    uint16_t event_count = CTX16(p, 124);
    event_count = (uint16_t)(event_count + advance);
    uint16_t control = *first_control;
    CTX16(p, 124) = event_count;
    em_write(em + 80u, event_count);

    r_lld_con_set_tx_power(link, control & 31u);
    r_lld_conn_dynamic_pti_process_hack(CTX8(p, 142));

    uint8_t ant[2];
    control = *em_halfword(em);
    r_bt_rma_get_ant_by_act(control & 31u, link, &ant[0], &ant[1]);

    uint32_t bits = (uint32_t)ant[0] << 7;
    check_field(bits & ~0x80u, 130u);
    em_update(em, 0x80u, bits);

    bits = (uint32_t)ant[1] << 6;
    check_field(bits & ~0x40u, 142u);
    em_update(em, 0x40u, bits);

    uint16_t state = CTX16(p, 132);
    CTX16(p, 132) = (uint16_t)(state & 0xbeffu);
    if ((state & 0x0200u) != 0u) {
        uint32_t hop = CTX8(p, 141);
        uint32_t count = CTX16(p, 126);
        uint32_t channel = CTX16(p, 128);
        channel = (count * hop + channel) % 37u;
        em_update(em + 22u, 0x3fu, channel);
        CTX16(p, 128) = (uint16_t)channel;
    }

    state = CTX16(p, 132);
    CTX16(p, 126) = 0u;
    if ((state & 1u) != 0u) {
        uint32_t half = (CTX32(p, 76) + 1u) >> 1;
        uint16_t encoded;
        if (half < 0x4000u) {
            encoded = (uint16_t)((half + 1u) >> 1);
        } else {
            uint32_t units = (half + 624u) / 625u;
            check_field(units & 0x8000u, 1195u);
            encoded = (uint16_t)(units | 0x8000u);
        }
        em_write(em + 26u, encoded);
    }

    uint32_t end_instant = 0u;
    uint8_t kind = CTX8(p, 70);
    if (kind != 0u) {
        uint16_t instant = CTX16(p, 68);
        uint16_t current = CTX16(p, 124);
        if ((uint16_t)(current - instant) <= 0x7ffeu) {
            if (kind == 2u) {
                check_field(CTX8(p, 56) & 0xe0u, 3102u);

                uint32_t hi = CTX8(p, 53);
                uint32_t lo = CTX8(p, 52);
                em_write(em + 34u, (uint16_t)((hi << 8) | lo));

                hi = CTX8(p, 55);
                lo = CTX8(p, 54);
                em_write(em + 36u, (uint16_t)((hi << 8) | lo));

                bits = CTX8(p, 56);
                check_field(bits & ~0x1fu, 1613u);
                em_update(em + 38u, 0x1fu, bits);
            }

            if (CTX8(p, 70) == 3u) {
                bits = (uint32_t)CTX8(p, 53) << 2;
                check_field(bits & ~0x0cu, 459u);
                em_update(em + 4u, 0x0cu, bits);

                bits = CTX8(p, 52);
                check_field(bits & ~0x03u, 471u);
                em_update(em + 4u, 0x03u, bits);
            }

            end_instant = 1u;
            if (CTX8(p, 70) == 1u)
                end_instant = CTX8(p, 67);
        }
    }

    struct prog_params params;
    params.callback = r_lld_con_frm_cbk;
    params.from_4 = CTX32(p, 4);
    params.link_byte = (uint8_t)link;
    params.from_8 = CTX32(p, 8);
    params.link_word = link;
    params.zero_21 = 0u;
    params.from_16 = CTX32(p, 16);
    params.zero_26 = 0u;
    params.zero_28 = 0u;
    params.from_22 = CTX8(p, 22);
    params.zero_25 = 0u;
    params.flags = 0x0f00u;

    uint32_t result = r_sch_prog_push(&params);
    if (CTX8(p, 143) != 2u)
        CTX8(p, 143) = 1u;

    if (end_instant != 0u)
        return r_lld_instant_proc_end(CTX8(p, 142));
    return result;
}
