/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * RV32 ILP32 ABI declarations. The return types of r_assert_err and
 * r_sch_prog_push capture a0, which the original callback leaves intact.
 */
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x3(uintptr_t tag, uint32_t arg1,
                                 uint32_t arg2, uint32_t arg3);
extern void r_lld_per_adv_evt_start_chm_upd(void *event);
extern void r_lld_per_adv_set_tx_power(uint32_t index, uint32_t power);
extern void r_lld_per_adv_dynamic_pti_process(void *event);
extern void r_bt_rma_get_ant_by_act(uint32_t power, uint32_t index,
                                   uint8_t *ant7, uint8_t *ant6);
extern uintptr_t r_assert_err(const char *condition, const char *file,
                              uint32_t line);
extern uintptr_t r_sch_prog_push(void *params);
extern void r_lld_per_adv_frm_cbk(void);

/*
 * The listing identifies .LC0 but does not include its bytes. At link time,
 * bind this reference to the original constant. If .LC0 is local to the
 * archive member, expose it or define it with the extracted bytes.
 */
extern const char assert_file[] __asm__("w59_lld_per_adv_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct prog_params {
    void (*frame_cb)(void);     /*  0 */
    uint32_t word4;             /*  4 */
    uint32_t word8;             /*  8 */
    uint32_t word12;            /* 12 */
    uint32_t index_word;        /* 16 */
    uint8_t byte20;             /* 20 */
    uint8_t byte21;             /* 21 */
    uint16_t half22;            /* 22 */
    uint8_t index_byte;         /* 24 */
    uint8_t byte25;             /* 25 */
    uint8_t byte26;             /* 26 */
    uint8_t unwritten27;        /* 27 */
    uint8_t byte28;             /* 28 */
    uint8_t unwritten29[3];     /* 29 */
};

struct callback_locals {
    uint8_t prefix[3];
    uint8_t ant7;
    struct prog_params prog;
};

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(struct prog_params, half22) == 22 &&
               offsetof(struct prog_params, byte28) == 28 &&
               sizeof(struct prog_params) == 32,
               "unexpected scheduler parameter layout");
_Static_assert(offsetof(struct callback_locals, prog) == 4,
               "unexpected antenna output layout");

static uint32_t read_word(const volatile uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

static uint16_t read_half(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static void write_half(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

static uintptr_t control_addr(uint32_t slot_offset)
{
    return r_emi_get_mem_addr_by_offset(1024u) + slot_offset;
}

static void update_antenna(uint32_t slot_offset, uint8_t antenna,
                           unsigned shift, uint32_t line)
{
    const uint32_t mask = UINT32_C(1) << shift;
    const uint32_t bits = (uint32_t)antenna << shift;

    if ((bits & ~mask) != 0u)
        (void)r_assert_err(NULL, assert_file, line);

    const uint16_t old = read_half(control_addr(slot_offset));
    const uintptr_t dst = control_addr(slot_offset);
    write_half(dst, (uint16_t)(((uint32_t)old & ~mask) | bits));
}

uintptr_t r_lld_per_adv_evt_start_cbk(void *event)
{
    if (event == NULL)
        return r_assert_err(NULL, assert_file, 965u);

    volatile uint8_t *const env = event;
    const uint32_t index = env[82];
    const uint32_t slot_offset = 90u * index;
    const uint32_t log_word4 = read_word(env + 4);
    const uintptr_t log_addr = control_addr(slot_offset);
    const uint32_t log_word8 = read_word(env + 8);
    const uint32_t log_power = read_half(log_addr) & 31u;

    r_ble_log_internal_x3(UINT32_C(0x40440132), log_word4,
                          (log_word8 << 16) | log_power, index);

    const uint16_t event_half76 =
        *(const volatile alias_u16 *)(env + 76);
    write_half(control_addr(slot_offset) + 80u, event_half76);
    r_lld_per_adv_evt_start_chm_upd(event);

    const uint32_t power = read_half(control_addr(slot_offset)) & 31u;
    r_lld_per_adv_set_tx_power(index, power);
    r_lld_per_adv_dynamic_pti_process(event);

    struct callback_locals locals;
    struct prog_params *const p = &locals.prog;
    uint8_t *const ant6 = (uint8_t *)p;
    r_bt_rma_get_ant_by_act(power, index, &locals.ant7, ant6);

    update_antenna(slot_offset, locals.ant7, 7u, 130u);
    update_antenna(slot_offset, *ant6, 6u, 142u);

    p->frame_cb = r_lld_per_adv_frm_cbk;
    p->word4 = read_word(env + 4);
    p->word12 = read_word(env + 16);
    p->index_byte = (uint8_t)index;
    p->index_word = index;
    p->byte20 = env[22];
    p->byte26 = 1u;
    p->word8 = 0u;
    p->byte21 = 0u;
    p->half22 = 0x0f00u;
    p->byte28 = 0u;
    p->byte25 = 0u;

    const uintptr_t result = r_sch_prog_push(p);
    env[83] = 1u;
    return result;
}
