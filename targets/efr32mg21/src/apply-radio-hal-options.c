/*
 * Reconstructed EFR32xG21 RAIL radio HAL option transition.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

typedef uint32_t state_word_t __attribute__((may_alias));
typedef uint16_t state_half_t __attribute__((may_alias));

#define STATE32(offset) (*(volatile state_word_t *)(state + (offset)))
#define STATE16(offset) (*(const volatile state_half_t *)(state + (offset)))
#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define REG8(address) (*(volatile uint8_t *)(uintptr_t)(address))

extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t);
extern uint32_t sli_rail_3339c86656af5bd3809fcaff6decfb50(volatile uint8_t *, uint32_t);
extern void sli_rail_b4349430825f42395f1799b2ff8bb1b4(void);
extern void sli_rail_98702195dd5df205b66d73f7f1b701b5(uint32_t, uint32_t);
extern void sli_rail_1161b5fbd248b16b9006cacb961f2bf2(const uint8_t *, uint32_t);
extern void sli_rail_0fcb2d75494993f121b931b03a54c62c(void);
extern void sli_rail_f9e5228e0d9c01913b590cb22fe86427(void);
extern void sli_rail_107f383da9004c7c039de184830a3649(void);
extern void sli_rail_d8be8114d0438e8c4744d07fb3afceb2(void);
extern void (*volatile sli_rail_2c83a429df0ac09a485d2660685c629a)(volatile uint8_t *, uint32_t);
extern uint32_t sli_rail_96577671910ba9d37f76eb1d7ff4f147(volatile uint8_t *, uint32_t);

uint32_t sli_rail_c1ee6010aaf86bbd071153c63f21d1bb(volatile uint8_t *state, uint32_t mask, uint32_t options)
{
    const uint32_t selected = mask & options;
    STATE32(148) = (STATE32(148) & ~mask) | selected;
    const uint32_t fifo = mask & 11u;
    REG32(0xb800604cu) = fifo & ~selected;
    REG32(0xb800504cu) = fifo & selected;

    if ((mask & 4u) && sli_rail_3339c86656af5bd3809fcaff6decfb50(state, 1)) {
        sli_rail_b4349430825f42395f1799b2ff8bb1b4();
        REG32(selected & 4u ? 0xb8015024u : 0xb8016024u) = 0x200u;
        REG32(0xb8022070u) = 4;
    }
    if (mask & 16u) {
        REG32(0xb8004054u) = selected & 16u ? 0 : 27u;
    }
    if (mask & 0x80u) {
        if (selected & 0x80u) {
            REG32(0xb8015020u) = 0x200000u;
            REG32(0xb8016100u) = 1;
            const uint32_t saved = CORE_EnterCritical();
            sli_rail_98702195dd5df205b66d73f7f1b701b5(3, 14);
            REG32(0xb800402cu) = 0x201u;
            CORE_ExitCritical(saved);
        }
        sli_rail_1161b5fbd248b16b9006cacb961f2bf2((const uint8_t *)state + 248, selected);
    }
    if (mask & 0x100u) {
        if (selected & 0x100u) {
            sli_rail_0fcb2d75494993f121b931b03a54c62c();
        } else {
            sli_rail_f9e5228e0d9c01913b590cb22fe86427();
        }
    }
    if (mask & 0x200u) {
        if (selected & 0x200u) {
            sli_rail_107f383da9004c7c039de184830a3649();
        } else {
            sli_rail_d8be8114d0438e8c4744d07fb3afceb2();
        }
    }
    if (mask & 0x460u) {
        if (selected & 0x400u) {
            if (state[37] & 1u) {
                const uint16_t channel = STATE16(46);
                const uint16_t first = STATE16(298);
                REG8(0xb0001ec4u) = first == channel || STATE16(300) == channel;
            }
        } else if ((mask & 0x400u) && (state[37] & 1u)) {
            REG8(0xb0001ec4u) = 0;
            sli_rail_2c83a429df0ac09a485d2660685c629a(state, 0);
        }
        REG32(0xb0001f4cu) = sli_rail_96577671910ba9d37f76eb1d7ff4f147(state, STATE32(228));
        REG32(0xb8020010u) = 128;
    }
    return 0;
}
