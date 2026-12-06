/*
 * Reconstructed EFR32xG21 RAIL radio HAL FIFO and timing defaults.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))
#define STATE32(offset) (*(volatile uint32_t *)(state + (offset)))
#define STATE16(offset) (*(volatile uint16_t *)(state + (offset)))

extern void sli_rail_0390333908b9b36d5ab834e553f87374(volatile uint8_t *);
extern void sli_rail_c95e9d4ad5fb39bdcaabe1c820867429(void);
extern uint32_t sli_rail_d02596bebc40577addedcb0f3fcccabb(uintptr_t handle, int8_t offset);
extern void sli_rail_c1ee6010aaf86bbd071153c63f21d1bb(volatile uint8_t *, uint32_t, uint32_t);
extern void sli_rail_e56520736dccfc6b4febe00b533ea27a(uint32_t, uint32_t, uint32_t,
                                                     uint32_t, uint32_t, uint32_t);
extern void sli_rail_538e671f17d827f5e8fbb6213721d612(void);

uint32_t sli_rail_f70cad743ef3526a2ef7ac090e6c385a(volatile uint8_t *state)
{
    STATE16(276) = 120;
    STATE32(260) = 130;
    STATE32(264) = 100;
    STATE32(268) = 100;
    STATE32(272) = 100;
    STATE32(256) = 100;
    state[304] = 12;
    STATE16(62) = 7;
    STATE32(72) = (uintptr_t)(state + 76);
    STATE16(46) = UINT16_MAX;
    STATE16(64) = UINT16_MAX;
    state[44] = UINT8_MAX;
    STATE16(50) = UINT16_MAX;
    STATE32(52) = UINT32_C(0xffff0040);
    STATE16(56) = UINT16_MAX;
    state[40] = 0;
    STATE32(168) = UINT32_MAX;
    STATE16(42) = UINT16_MAX;
    state[38] = UINT8_MAX;

    sli_rail_0390333908b9b36d5ab834e553f87374(state);
    sli_rail_c95e9d4ad5fb39bdcaabe1c820867429();
    sli_rail_d02596bebc40577addedcb0f3fcccabb((uintptr_t)state, (int8_t)state[40]);
    REG32(0xb800404cu) = 96;
    REG32(0x5400402cu) = 4095;
    REG32(0x5400405cu) = 4095;
    REG32(0xb800504cu) = 96;
    REG32(0xb8022070u) = 64;
    sli_rail_c1ee6010aaf86bbd071153c63f21d1bb(state, UINT32_MAX, STATE32(148));
    sli_rail_e56520736dccfc6b4febe00b533ea27a(0, 0x202u, 0, 0x202u, 14, 14);
    sli_rail_538e671f17d827f5e8fbb6213721d612();
    return 0;
}
