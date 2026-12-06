/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* The disassembly does not include the contents of the local .LC0 string.
   Override this literal if the original assertion filename is available. */
#ifndef LLD_INIT_ASSERT_FILE
#define LLD_INIT_ASSERT_FILE "lld_init.c"
#endif

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern const void *volatile lld_init_env;
extern const uint8_t rwip_priority[];

extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x3(uint32_t tag, uint32_t arg1,
                                 uint32_t arg2, uint32_t arg3);
extern void r_bt_rma_get_ant_by_act(uint32_t channel, uint32_t activity,
                                   uint8_t *ant7, uint8_t *ant6);
extern uint32_t r_assert_err(const char *condition, const char *file,
                             uint32_t line);
extern uint32_t r_lld_init_compute_winoffset(uint32_t interval,
                                             uint32_t offset,
                                             uint32_t mode,
                                             uint32_t timestamp);
extern void r_lld_init_set_tx_power(uint32_t activity, uint32_t channel);
extern void r_lld_init_frm_cbk(void);
extern void r_sch_prog_push(void *request);
extern uint32_t r_sch_slice_bg_add(uint32_t count);

struct prog_request {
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
    uint8_t untouched29_31[3];
};

_Static_assert(offsetof(struct prog_request, word04) == 4, "RV32 layout");
_Static_assert(offsetof(struct prog_request, byte20) == 20, "RV32 layout");
_Static_assert(offsetof(struct prog_request, byte28) == 28, "RV32 layout");
_Static_assert(sizeof(struct prog_request) == 32, "RV32 layout");

static uint8_t load8(const void *base, size_t offset)
{
    return *(const volatile uint8_t *)((uintptr_t)base + offset);
}

static uint16_t load16(const void *base, size_t offset)
{
    return *(const volatile alias_u16 *)((uintptr_t)base + offset);
}

static uint32_t load32(const void *base, size_t offset)
{
    return *(const volatile alias_u32 *)((uintptr_t)base + offset);
}

static volatile alias_u16 *exchange_halfword(uint32_t offset)
{
    return (volatile alias_u16 *)
        (r_emi_get_mem_addr_by_offset(1024) + offset);
}

static void write_antenna_field(uint32_t offset, unsigned shift,
                                uint8_t antenna, uint32_t assert_line)
{
    uint32_t mask = UINT32_C(1) << shift;
    uint32_t bits = (uint32_t)antenna << shift;

    if (bits & ~mask)
        (void)r_assert_err(NULL, LLD_INIT_ASSERT_FILE, assert_line);

    /* The original resolves the exchange-memory base separately for
       the read and the write. */
    uint16_t previous = *exchange_halfword(offset);
    *exchange_halfword(offset) = (uint16_t)((previous & ~mask) | bits);
}

static void write_window_offset(const void *event, const void *env,
                                uint8_t mode, size_t env_offset,
                                uint32_t exchange_offset)
{
    uint32_t timestamp = load32(event, 4);
    uint16_t offset = load16(env, env_offset + 2);
    uint16_t interval = load16(env, env_offset);
    uint32_t result =
        r_lld_init_compute_winoffset(interval, offset, mode, timestamp);

    *exchange_halfword(exchange_offset) = (uint16_t)result;
}

uint32_t r_lld_init_evt_start_cbk(void *event)
{
    if (event == NULL)
        return r_assert_err(NULL, LLD_INIT_ASSERT_FILE, 1461);

    uint8_t activity = load8(event, 82);
    uint32_t entry_offset = (uint32_t)activity * 90;
    const void *env = lld_init_env;

    volatile alias_u16 *entry = exchange_halfword(entry_offset);
    uint32_t event_word8 = load32(event, 8);
    uint32_t event_word4 = load32(event, 4);
    uint32_t channel = *entry & UINT32_C(31);
    r_ble_log_internal_x3(UINT32_C(0x40420129), event_word4,
                          (event_word8 << 16) | channel, activity);

    struct prog_request request;
    uint8_t ant7;
    uint8_t mode = load8(event, 62);

    /* The second antenna output occupies the first byte of the stack
       slot later used for the scheduler request. */
    r_bt_rma_get_ant_by_act(channel, activity, &ant7, (uint8_t *)&request);
    write_antenna_field(entry_offset, 7, ant7, 130);
    uint8_t ant6 = load8(&request, 0);
    write_antenna_field(entry_offset, 6, ant6, 142);

    write_window_offset(event, env, mode, 12, entry_offset + 30);
    write_window_offset(event, env, mode, 22, entry_offset + 54);
    write_window_offset(event, env, mode, 32, entry_offset + 58);
    r_lld_init_set_tx_power(activity, channel);

    request.callback = r_lld_init_frm_cbk;
    request.word04 = load32(event, 4);
    request.byte24 = activity;
    event_word8 = load32(event, 8);
    request.byte21 = 0;
    request.byte28 = 0;
    request.word08 = event_word8;
    uint8_t event_byte81 = load8(event, 81);
    request.byte25 = 0;
    request.word16 = event_byte81;
    request.word12 = load32(event, 16);
    request.byte20 = load8(event, 22);
    request.byte22 = load8(rwip_priority, 2);
    request.byte23 = 15;
    request.byte26 = (uint8_t)(load8(event, 61) == 1);
    r_sch_prog_push(&request);

    /* Preserve the value left in a0 by the final external call. */
    uint32_t result = r_sch_slice_bg_add(1);
    *((volatile uint8_t *)event + 49) = 1;
    return result;
}
