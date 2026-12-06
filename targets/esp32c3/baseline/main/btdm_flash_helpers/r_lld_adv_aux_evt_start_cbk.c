/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);
extern void r_lld_adv_sync_info_set(uint32_t index);
extern void r_lld_adv_set_tx_power(uint32_t index, uint32_t activity);
extern void r_lld_adv_dynamic_pti_process(void *env, uint32_t auxiliary,
                                          uint32_t sync_info_set);
extern void r_bt_rma_get_ant_by_act(uint32_t activity, uint32_t index,
                                    uint8_t *ant7, uint8_t *ant6);
extern void r_lld_adv_frm_cbk(void);
extern uint32_t r_sch_prog_push(void *program);
extern uint32_t r_assert_err(uint32_t condition, const char *site,
                             uint32_t line);
extern void *volatile p_lld_env;

/*
 * The listing identifies the assertion operand as .LC0 but does not include
 * its contents. Bind that symbol at link time, or define LLD_ADV_ASSERT_SITE
 * to the recovered string or its address.
 */
#ifndef LLD_ADV_ASSERT_SITE
extern const char lld_adv_assert_site[] __asm__("w59_lld_adv_LC0");
#define LLD_ADV_ASSERT_SITE lld_adv_assert_site
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint8_t load8(uintptr_t addr)
{
    return *(const volatile uint8_t *)addr;
}

static inline uint16_t load16(uintptr_t addr)
{
    return *(const volatile alias_u16 *)addr;
}

static inline uint32_t load32(uintptr_t addr)
{
    return *(const volatile alias_u32 *)addr;
}

static inline void store8(uintptr_t addr, uint8_t value)
{
    *(volatile uint8_t *)addr = value;
}

static inline void store16(uintptr_t addr, uint16_t value)
{
    *(volatile alias_u16 *)addr = value;
}

struct adv_aux_program {
    void (*callback)(void);
    uint32_t word04;
    uint32_t word08;
    uint32_t word12;
    uint32_t word16;
    uint8_t byte20;
    uint8_t byte21;
    uint8_t byte22;
    uint8_t byte23;
    uint8_t byte24;
    uint8_t byte25;
    uint8_t byte26;
    uint8_t untouched27;
    uint8_t byte28;
};

struct adv_aux_scratch {
    uint8_t prefix[3];
    uint8_t ant7;
    struct adv_aux_program program;
};

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(offsetof(struct adv_aux_program, byte20) == 20,
               "scheduler record layout");
_Static_assert(offsetof(struct adv_aux_program, byte28) == 28,
               "scheduler record layout");
_Static_assert(sizeof(struct adv_aux_program) == 32,
               "scheduler record size");
_Static_assert(offsetof(struct adv_aux_scratch, program) == 4,
               "antenna output layout");

uint32_t r_lld_adv_aux_evt_start_cbk(void *event)
{
    if (event == NULL)
        return r_assert_err(0, LLD_ADV_ASSERT_SITE, 2548);

    const uintptr_t ev = (uintptr_t)event;
    const uint32_t index = load8(ev + 83);
    const uint32_t control_offset = 90u * index;
    uint32_t sync_info_set = 0;

    uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
    const uint32_t log_hi = load32(ev + 8);
    const uint32_t log_arg1 = load32(ev + 4);
    const uint32_t activity = load16(base + control_offset) & 31u;
    const uint32_t aux_offset = 14u * (uint8_t)(9u * index);

    r_ble_log_internal_x3(0x404000ebu, log_arg1,
                         (log_hi << 16) | activity, index);

    if ((load16(ev + 64) & 19u) == 0 &&
        load32(ev + 52) != 0 &&
        load8(ev + 96) == 0) {
        const uint32_t sync_index = load8(ev + 83);
        sync_info_set = 1;
        r_lld_adv_sync_info_set(sync_index);
    }

    const uint32_t deadline = load32(ev + 36);
    if (deadline != UINT32_MAX) {
        const uint32_t delta = deadline - load32(ev + 4);
        base = r_emi_get_mem_addr_by_offset(1024);
        store16(base + control_offset + 32, (uint16_t)((delta << 15) >> 16));
    }

    const uintptr_t lld_env = (uintptr_t)p_lld_env;
    const uint32_t field93 = load8(ev + 93);
    const uint32_t field70 = (uint32_t)load8(ev + 70) << 8;
    const uint32_t env_bit = (uint32_t)(load16(lld_env + 212) < 51u) << 6;

    if ((field93 & ~63u) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_SITE, 688);

    base = r_emi_get_mem_addr_by_offset(0x1400);
    store16(base + aux_offset + 8, (uint16_t)(field70 | env_bit | field93));

    const uint32_t field92 = (uint32_t)load8(ev + 92) << 5;
    const uint32_t field71 = load16(ev + 70) >> 8;
    if ((field92 & ~0xe0u) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_SITE, 796);
    if ((field71 & ~31u) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_SITE, 797);

    base = r_emi_get_mem_addr_by_offset(0x1400);
    store16(base + aux_offset + 10, (uint16_t)(field92 | field71));

    r_lld_adv_set_tx_power(index, activity);
    r_lld_adv_dynamic_pti_process((void *)(ev - 52), 1, sync_info_set);

    struct adv_aux_scratch scratch;
    struct adv_aux_program *const program = &scratch.program;
    uint8_t *const ant6_out = (uint8_t *)(void *)program;
    r_bt_rma_get_ant_by_act(activity, index, &scratch.ant7, ant6_out);

    const uint32_t ant7 = (uint32_t)scratch.ant7 << 7;
    if ((ant7 & ~0x80u) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_SITE, 130);

    base = r_emi_get_mem_addr_by_offset(1024);
    uint32_t control = load16(base + control_offset);
    base = r_emi_get_mem_addr_by_offset(1024);
    store16(base + control_offset, (uint16_t)((control & ~0x80u) | ant7));

    const uint32_t ant6 = (uint32_t)*ant6_out << 6;
    if ((ant6 & ~0x40u) != 0)
        (void)r_assert_err(0, LLD_ADV_ASSERT_SITE, 142);

    base = r_emi_get_mem_addr_by_offset(1024);
    control = load16(base + control_offset);
    base = r_emi_get_mem_addr_by_offset(1024);
    store16(base + control_offset, (uint16_t)((control & ~0x40u) | ant6));

    program->callback = r_lld_adv_frm_cbk;
    const uint32_t word04 = load32(ev + 4);
    program->byte24 = (uint8_t)index;
    program->word04 = word04;
    const uint32_t word12 = load32(ev + 16);
    program->word16 = index;
    program->word08 = 0;
    program->word12 = word12;
    const uint8_t field22 = load8(ev + 22);
    program->byte21 = 0;
    program->byte26 = 0;
    program->byte20 = field22;
    program->byte22 = field22;
    program->byte23 = 15;
    program->byte28 = 0;
    program->byte25 = 0;

    const uint32_t result = r_sch_prog_push(program);
    store8(ev + 85, 1);
    return result;
}
