/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/*
 * The listing identifies .LC0 but does not include its bytes. Define
 * LLD_TEST_ASSERT_FILE to the exact string literal from lld_test.o, or
 * expose that constant as a link-visible .LC0 when linking this unit.
 */
#ifndef LLD_TEST_ASSERT_FILE
extern const char lld_test_assert_file[] __asm__("w59_lld_test_LC0");
#define LLD_TEST_ASSERT_FILE lld_test_assert_file
#endif

extern void *lld_test_env;
extern uintptr_t r_assert_err(uint32_t, const char *, uint32_t);
extern volatile uint16_t *r_emi_get_mem_addr_by_offset(uint32_t);
extern void r_lld_test_set_tx_power(uint32_t, uint32_t);
extern void r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_bt_rma_get_ant_by_act(uint32_t, uint32_t, uint8_t *, uint8_t *);
extern void r_lld_test_frm_cbk(void);
extern uintptr_t r_sch_prog_push(void *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

struct test_program {
    void (*frame_cbk)(void);
    uint32_t word_04;
    uint32_t word_08;
    uint32_t word_12;
    uint32_t word_16;
    uint8_t byte_20;
    uint8_t byte_21;
    uint16_t half_22;
    uint16_t half_24;
    uint8_t byte_26;
    uint8_t untouched_27;
    uint8_t byte_28;
};

struct test_scratch {
    uint8_t prefix[3];
    uint8_t ant_0;
    struct test_program program;
};

_Static_assert(sizeof(void *) == 4, "requires ILP32");
_Static_assert(offsetof(struct test_scratch, program) == 4, "scratch layout");
_Static_assert(offsetof(struct test_program, byte_20) == 20, "program layout");
_Static_assert(offsetof(struct test_program, half_22) == 22, "program layout");
_Static_assert(offsetof(struct test_program, half_24) == 24, "program layout");
_Static_assert(offsetof(struct test_program, byte_28) == 28, "program layout");
_Static_assert(sizeof(struct test_program) == 32, "program size");

/* Preserve the value left in a0 by the last external call. */
uintptr_t r_lld_test_evt_start_cbk(void *event)
{
    uint8_t *env = event;
    struct test_scratch scratch;
    volatile struct test_program *program = &scratch.program;
    uint8_t *ant_1 = (uint8_t *)&scratch.program;
    uint32_t power, word_04, word_08, word_16, bits;
    uint8_t byte_22;
    uint16_t old;
    volatile uint16_t *dst;
    uintptr_t result;

    if (lld_test_env != event)
        (void)r_assert_err(0, LLD_TEST_ASSERT_FILE, 387);

    if (env == NULL)
        return r_assert_err(0, LLD_TEST_ASSERT_FILE, 431);

    power = *r_emi_get_mem_addr_by_offset(1024) & 31u;
    r_lld_test_set_tx_power(0, power);

    word_08 = *(const volatile alias_u32 *)(env + 8);
    word_04 = *(const volatile alias_u32 *)(env + 4);
    r_ble_log_internal_x3(0x40260167u, word_04, (word_08 << 16) | power, 0);

    r_bt_rma_get_ant_by_act(power, 0, &scratch.ant_0, ant_1);

    bits = (uint32_t)*(volatile uint8_t *)&scratch.ant_0 << 7;
    if ((bits & ~0x80u) != 0)
        (void)r_assert_err(0, LLD_TEST_ASSERT_FILE, 130);

    old = *r_emi_get_mem_addr_by_offset(1024);
    dst = r_emi_get_mem_addr_by_offset(1024);
    *dst = (uint16_t)(((uint32_t)old & ~0x80u) | bits);

    bits = (uint32_t)*(volatile uint8_t *)ant_1 << 6;
    if ((bits & ~0x40u) != 0)
        (void)r_assert_err(0, LLD_TEST_ASSERT_FILE, 142);

    old = *r_emi_get_mem_addr_by_offset(1024);
    dst = r_emi_get_mem_addr_by_offset(1024);
    *dst = (uint16_t)(((uint32_t)old & ~0x40u) | bits);

    program->frame_cbk = r_lld_test_frm_cbk;
    word_04 = *(const volatile alias_u32 *)(env + 4);
    program->word_08 = 0;
    program->word_04 = word_04;
    word_16 = *(const volatile alias_u32 *)(env + 16);
    program->word_16 = 0;
    program->byte_28 = 0;
    program->word_12 = word_16;
    byte_22 = *(const volatile uint8_t *)(env + 22);
    program->byte_21 = 0;
    program->half_24 = 0;
    program->byte_20 = byte_22;
    program->half_22 = 0x0f00;
    program->byte_26 = 0;

    result = r_sch_prog_push(&scratch.program);
    *(volatile uint8_t *)(env + 42) = 1;
    return result;
}
