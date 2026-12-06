/*
 * Reconstructed EFR32xG21 RAIL radio PHY startup sequence.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

extern void sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff(void);
extern void sli_rail_c34bfa9af18e68c24adf7137035e88f0(void);
extern void sli_rail_32732aa1d78833fa65026efd536f2c3e(const uint32_t *);
extern void sli_rail_0a958662e0f9b48ba3742030a3e4e70c(void);
extern void sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9(void);
extern void sli_rail_2867cf1f7327fd002fccf5d8ded311be(void);
extern void sli_rail_4baddb3f7581dff171ab25f7b0ebdad3(void);
extern void sli_rail_970d9248a37232567f89ad6c94dd6fe8(uint8_t *, uint32_t, uintptr_t, uint32_t);
extern void sli_rail_6fba69fb8464276fb40686c982612f36(uint32_t, uint32_t);
extern uint32_t sli_rail_e37c2f8c4e95a72e70099c8f3fa2cfe4(void);
extern void sli_rail_205167ae842e22724c3f35c6430eeddb(uint32_t, uint32_t, uint32_t);
extern void sli_rail_ffff6fd8b93bee8f8f3297dc48915167(void);
extern void sli_rail_c36d58880426266e9a928d6ac9ae9371(uint32_t);

void sli_rail_0390333908b9b36d5ab834e553f87374(uint8_t *state)
{
    sli_rail_83b3e2e99c8f4d3fd0b62943447c7cff();
    sli_rail_c34bfa9af18e68c24adf7137035e88f0();
    sli_rail_32732aa1d78833fa65026efd536f2c3e((const uint32_t *)state);
    sli_rail_0a958662e0f9b48ba3742030a3e4e70c();
    sli_rail_a2bb09bbf0f5a66273c06b6551b0acd9();
    sli_rail_2867cf1f7327fd002fccf5d8ded311be();
    sli_rail_4baddb3f7581dff171ab25f7b0ebdad3();
    sli_rail_970d9248a37232567f89ad6c94dd6fe8(state + 248, REG32(0xb0001ffcu), 0xb0001f58u, 7u);
    sli_rail_6fba69fb8464276fb40686c982612f36(0, 0x01000000u);
    REG32(0xb801d100u) = 0x02000000u;
    sli_rail_6fba69fb8464276fb40686c982612f36(1, 0x00200000u);
    if (!sli_rail_e37c2f8c4e95a72e70099c8f3fa2cfe4()) {
        sli_rail_205167ae842e22724c3f35c6430eeddb(0, 20, 914);
    }
    sli_rail_ffff6fd8b93bee8f8f3297dc48915167();
    sli_rail_c36d58880426266e9a928d6ac9ae9371(1);
}
