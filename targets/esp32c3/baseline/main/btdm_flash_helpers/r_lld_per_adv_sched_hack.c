/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 ABI. The return declarations for the logging and assertion
 * calls expose the raw a0 value left by each call, even if its source-level
 * prototype was void.
 */
extern unsigned char *lld_per_adv_env[];
extern const uint8_t rwip_priority[];
extern uint32_t r_lld_read_clock(void);
extern uint32_t r_sch_arb_insert(void *event);
extern uint32_t r_ble_log_internal_x1(uint32_t descriptor, uint32_t arg);
extern uint32_t r_assert_param(uint32_t timestamp, uint32_t clock,
                               const char *file, uint32_t line);

/*
 * The disassembly identifies the assertion string by relocation but does
 * not include its bytes. The link must expose the original lld_per_adv.o
 * constant under this name (or an exported alias selected at build time).
 */
#ifndef LLD_PER_ADV_ASSERT_FILE_SYMBOL
#define LLD_PER_ADV_ASSERT_FILE_SYMBOL "w59_lld_per_adv_LC0"
#endif
extern const char lld_per_adv_assert_file[]
    __asm__(LLD_PER_ADV_ASSERT_FILE_SYMBOL);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

#define FIELD32(p, n) (*(volatile alias_u32 *)((p) + (n)))
#define FIELD16(p, n) (*(volatile alias_u16 *)((p) + (n)))
#define FIELD8(p, n)  (*(volatile unsigned char *)((p) + (n)))

#define CLOCK_MASK UINT32_C(0x0fffffff)

static inline void advance_event(unsigned char *event, uint32_t timestamp,
                                 uint32_t interval)
{
    FIELD32(event, 4) = (timestamp + interval) & CLOCK_MASK;
    FIELD16(event, 76) = (uint16_t)(FIELD16(event, 76) + 1u);
}

uint32_t r_lld_per_adv_sched_hack(uint32_t activity_id)
{
    unsigned char *event = lld_per_adv_env[activity_id];
    uint32_t timestamp = FIELD32(event, 4);
    uint32_t interval = FIELD32(event, 64);

    advance_event(event, timestamp, interval);
    const uint32_t clock = r_lld_read_clock();

    for (;;) {
        timestamp = FIELD32(event, 4);
        if (((clock - timestamp) & CLOCK_MASK) > UINT32_C(0x07fffffe))
            break;

        interval = FIELD32(event, 64);
        advance_event(event, timestamp, interval);
    }

    uint32_t failures = 0;
    uint32_t inserted = 0;

    while (failures < 15u) {
        if (r_sch_arb_insert(event) == 0u) {
            inserted = 1;
            break;
        }

        const uint8_t priority = FIELD8(event, 22);
        const uint8_t increment =
            ((const volatile uint8_t *)rwip_priority)[19];
        ++failures;
        FIELD8(event, 22) = (uint8_t)(priority + increment);

        interval = FIELD32(event, 64);
        timestamp = FIELD32(event, 4);
        advance_event(event, timestamp, interval);
    }

    const uint32_t log_arg = ((uint32_t)FIELD8(event, 83) << 24)
                           | (failures << 16)
                           | (inserted << 8)
                           | activity_id;
    const uint32_t log_result =
        r_ble_log_internal_x1(UINT32_C(0x4044012c), log_arg);

    if (inserted != 0u) {
        FIELD8(event, 83) = 0;
        return log_result;
    }

    return r_assert_param(FIELD32(event, 4), clock,
                          lld_per_adv_assert_file, 319u);
}
