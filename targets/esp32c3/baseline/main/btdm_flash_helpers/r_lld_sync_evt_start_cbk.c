/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

/*
 * The disassembly does not include the bytes of .LC0. Define
 * LLD_SYNC_ASSERT_FILE to the original string literal if assertion
 * diagnostics must match exactly.
 */
#ifndef LLD_SYNC_ASSERT_FILE
#define LLD_SYNC_ASSERT_FILE "lld_sync.c"
#endif

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");

typedef uint32_t sync_word_t __attribute__((__may_alias__));

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                  uint32_t arg2, uint32_t arg3);
extern void r_lld_sync_scan_dynamic_pti_process(void *env, uint32_t arg);
extern void r_bt_rma_get_ant_by_act(uint32_t activity, uint32_t index,
                                   uint8_t *first, uint8_t *second);
extern void r_lld_sync_frm_cbk(void);

/* RV32 ABI declarations: forward the value left in a0 by either call. */
extern uintptr_t r_assert_err(const char *condition, const char *file,
                              uint32_t line);
extern uintptr_t r_sch_prog_push(void *record);

static uint32_t sync_load_word(const volatile uint8_t *p)
{
    return *(const volatile sync_word_t *)p;
}

static volatile uint16_t *sync_control(uint32_t displacement)
{
    return (volatile uint16_t *)
        (r_emi_get_mem_addr_by_offset(1024u) + displacement);
}

static void sync_store_word(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

uintptr_t r_lld_sync_evt_start_cbk(void *env)
{
    if (env == 0)
        return r_assert_err(0, LLD_SYNC_ASSERT_FILE, 1263u);

    volatile uint8_t *ctx = env;
    const uint32_t index = ctx[85];
    const uint32_t displacement = index * 90u;
    const uint32_t log_arg1 = sync_load_word(ctx + 4);

    volatile uint16_t *control = sync_control(displacement);
    const uint32_t log_high = sync_load_word(ctx + 8) << 16;
    const uint32_t log_low = *control & 31u;
    r_ble_log_internal_x3(0x40450161u, log_arg1, log_high | log_low, index);

    r_lld_sync_scan_dynamic_pti_process(env, 0u);

    /* The second antenna output is at the start of the later record. */
    _Alignas(16) uint8_t scratch[64];
    uint8_t *const record = scratch + 32;

    control = sync_control(displacement);
    const uint32_t activity = *control & 31u;
    r_bt_rma_get_ant_by_act(activity, index, record - 1, record);

    const uint32_t first = (uint32_t)record[-1] << 7;
    if ((first & ~0x80u) != 0)
        (void)r_assert_err(0, LLD_SYNC_ASSERT_FILE, 130u);

    uint32_t old = *sync_control(displacement);
    control = sync_control(displacement);
    *control = (uint16_t)((old & ~0x80u) | first);

    const uint32_t second = (uint32_t)record[0] << 6;
    if ((second & ~0x40u) != 0)
        (void)r_assert_err(0, LLD_SYNC_ASSERT_FILE, 142u);

    old = *sync_control(displacement);
    control = sync_control(displacement);
    *control = (uint16_t)((old & ~0x40u) | second);

    void (*const callback)(void) = r_lld_sync_frm_cbk;
    _Static_assert(sizeof callback == 4, "requires RV32 function pointers");
    memcpy(record, &callback, sizeof callback);

    sync_store_word(record + 4, sync_load_word(ctx + 4));
    const uint32_t word8 = sync_load_word(ctx + 8);
    record[24] = (uint8_t)index;
    record[26] = 1;
    sync_store_word(record + 8, word8);

    const uint32_t current_index = ctx[85];
    record[21] = 0;
    record[28] = 0;
    sync_store_word(record + 16, current_index);

    const uint32_t word16 = sync_load_word(ctx + 16);
    record[25] = 0;
    sync_store_word(record + 12, word16);

    const uint8_t timing = ctx[22];
    record[20] = timing;
    record[22] = timing;
    record[23] = 15;
    /* Offsets 27 and 29–31 are not initialized by the original. */

    const uintptr_t result = r_sch_prog_push(record);
    ctx[91] = 1;
    ctx[100] = 0;
    return result;
}
