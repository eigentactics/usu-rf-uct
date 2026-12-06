/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The listing does not include the contents of .LC0 and .LC1 or the
 * identity of the byte at .LANCHOR0. When linking this replacement, expose
 * those three original locations (or provide linker aliases to them).
 * In particular, the flag must be the original shared byte, not a copy.
 */
extern const char sch_prog_assert_text[] __asm__("w59_sch_prog_LC0");
extern const char sch_prog_late_format[] __asm__("w59_sch_prog_LC1");
extern volatile uint8_t sch_prog_late_flag __asm__("w59_sch_prog_LANCHOR0");

extern volatile uint8_t sch_prog_env[];
extern volatile int32_t g_bt_plf_log_level;

typedef struct {
    uint32_t coarse;
    uint32_t fine;
} rwip_time_regs_t;

extern rwip_time_regs_t r_rwip_time_get(void);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);

/* Declare the a0 result explicitly to preserve the original exit paths. */
extern uintptr_t r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uintptr_t r_ble_log_internal_x3(uint32_t, uint32_t, uint32_t, uint32_t);
extern int ets_printf(const char *format, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint32_t load_event_word(const volatile uint8_t *event, unsigned offset)
{
    return *(const volatile alias_u32 *)(event + offset);
}

static uint32_t log_time(uint32_t coarse, uint32_t fine)
{
    return (uint32_t)(((uint64_t)coarse * 625u + fine) >> 1);
}

uintptr_t r_sch_prog_ble_push_hack(const void *event_ptr, uint32_t mode)
{
    const volatile uint8_t *event = event_ptr;
    uint32_t slot = sch_prog_env[0x101];

    if (event[25] != 0)
        return (uintptr_t)event_ptr;

    uint32_t selector = event[28];
    uint32_t field = (uint32_t)event[23] << 8;
    if (selector != 0)
        selector = event[29];

    if ((field & 0xe000u) != 0)
        r_assert_err(0, sch_prog_assert_text, 803);
    if (selector > 3u)
        r_assert_err(0, sch_prog_assert_text, 804);

    const uint32_t slot_offset = slot << 4;
    uintptr_t base = r_emi_get_mem_addr_by_offset(0);
    *(volatile alias_u16 *)(base + slot_offset + 14u) =
        (uint16_t)(field | selector);

    uint32_t index = event[24];
    base = r_emi_get_mem_addr_by_offset(0);
    uint32_t bit8 = event[26];
    *(volatile alias_u16 *)(base + slot_offset + 8u) =
        (uint16_t)((index * 90u + 1024u) >> 1);

    uint32_t extended = event[28];
    uint32_t count = event[20];
    if (count > 31u)
        count = 31u;

    uint32_t control = (count << 11) | (mode << 10) | 2u;
    if (extended != 0) {
        uint32_t bit7 = event[27];
        uint32_t bit9 = event[30];

        if (bit9 > 1u)
            r_assert_err(0, sch_prog_assert_text, 262);
        if (bit8 > 1u)
            r_assert_err(0, sch_prog_assert_text, 263);
        if (bit7 > 1u)
            r_assert_err(0, sch_prog_assert_text, 264);

        control |= (bit9 << 9) | (bit7 << 7) | 0x40u;
    } else if (bit8 > 1u) {
        r_assert_err(0, sch_prog_assert_text, 263);
    }
    control |= bit8 << 8;

    base = r_emi_get_mem_addr_by_offset(0);
    *(volatile alias_u16 *)(base + slot_offset) = (uint16_t)control;

    const uint32_t clock_mask = 0x0fffffffu;
    rwip_time_regs_t now = r_rwip_time_get();
    now.fine += 350u;
    while (now.fine > 624u) {
        now.coarse = (now.coarse + 1u) & clock_mask;
        now.fine -= 625u;
    }

    uint32_t target_coarse = load_event_word(event, 4);
    uint32_t delta = (target_coarse - now.coarse) & clock_mask;
    if (delta > 0x07fffffeu ||
        (target_coarse == now.coarse &&
         load_event_word(event, 8) < now.fine)) {
        sch_prog_late_flag = 1;

        base = r_emi_get_mem_addr_by_offset(0);
        uint16_t old_control = *(const volatile alias_u16 *)(base + slot_offset);
        base = r_emi_get_mem_addr_by_offset(0);

        target_coarse = load_event_word(event, 4);
        uint32_t target_fine = load_event_word(event, 8);
        *(volatile alias_u16 *)(base + slot_offset) =
            (uint16_t)((old_control & 0xffc7u) | 0x30u);

        uintptr_t result = r_ble_log_internal_x2(
            0x6069022eu, log_time(now.coarse, now.fine),
            log_time(target_coarse, target_fine));

        if (g_bt_plf_log_level <= 0)
            return result;

        target_fine = load_event_word(event, 8);
        target_coarse = load_event_word(event, 4);
        return (uintptr_t)ets_printf(sch_prog_late_format,
                                     target_coarse, target_fine,
                                     now.coarse, now.fine);
    }

    sch_prog_late_flag = 0;
    if (slot > 15u)
        r_assert_err(0, sch_prog_assert_text, 6648);

    *(volatile uint32_t *)(uintptr_t)0x60031100u = 0x80000000u | slot;

    target_coarse = load_event_word(event, 4);
    uint32_t target_fine = load_event_word(event, 8);
    uint32_t context = event[24];
    uint32_t detail = load_event_word(event, 12);

    return r_ble_log_internal_x3(0x4069022fu,
                                 log_time(target_coarse, target_fine),
                                 detail, (context << 8) | slot);
}
