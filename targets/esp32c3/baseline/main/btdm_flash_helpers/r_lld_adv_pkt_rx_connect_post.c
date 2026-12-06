/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern const uint8_t *p_lld_env;
extern const uint8_t *volatile lld_adv_env[];
extern const uint8_t sdk_cfg_priv_opts[];
extern const uint16_t lld_exp_sync_pos_tab[];

extern uint8_t *r_ke_msg_alloc(uint32_t id, uint32_t dest,
                               uint32_t src, uint32_t size);
extern const uint8_t *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);
extern void r_ke_msg_send(void *message);

/* Forward the logger's a0, as the original tail call does. */
extern uint32_t r_ble_log_internal_x2(uint32_t tag, uint32_t arg1,
                                     uint32_t arg2);

/* Keep these as external calls rather than compiler-expanded copies. */
extern void *adv_post_memcpy(void *dst, const void *src, size_t size)
    __asm__("memcpy");

/* The listing does not include .LC0. This is unused on valid inputs.
 * Set this macro to the archive's literal if assertion paths are needed. */
#ifndef ADV_POST_ASSERT_FILE
#define ADV_POST_ASSERT_FILE "lld_adv.c"
#endif

typedef uint16_t adv_u16_alias __attribute__((__may_alias__));
typedef uint32_t adv_u32_alias __attribute__((__may_alias__));

static inline uint8_t adv_read8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline uint16_t adv_read16(const void *p)
{
    return *(const volatile adv_u16_alias *)p;
}

static inline void adv_write8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static inline void adv_write16(void *p, uint16_t value)
{
    *(volatile adv_u16_alias *)p = value;
}

static inline void adv_write32(void *p, uint32_t value)
{
    *(volatile adv_u32_alias *)p = value;
}

uint32_t r_lld_adv_pkt_rx_connect_post(uint32_t adv_id,
                                       const uint8_t *packet,
                                       const void *addr_at_21,
                                       const void *addr_at_15,
                                       const void *addr_at_9,
                                       uint32_t flag)
{
    const uint32_t index = adv_read8(p_lld_env + 216);
    const uint32_t desc = 20u * index;
    uint8_t *const msg = r_ke_msg_alloc(519, 0, 255, 60);

    const uint32_t high =
        adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 10);
    if ((high & 0xf000u) != 0)
        r_assert_err(NULL, ADV_POST_ASSERT_FILE, 1000);

    uint32_t clock = (high << 16) |
        adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 8);
    const uint32_t phase =
        adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 12);
    const uint32_t phy =
        adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 6) >> 14;

    uint16_t fine_bits = (uint16_t)(624u - (phase & 1023u) -
                                   2u * adv_read16(lld_exp_sync_pos_tab + phy));
    if ((adv_read8(sdk_cfg_priv_opts + 60) & 8u) != 0 && phy >= 2u)
        fine_bits = (uint16_t)(fine_bits -
                               2u * adv_read16(sdk_cfg_priv_opts + 62));

    int32_t fine = (int32_t)(fine_bits ^ 0x8000u) - 0x8000;
    if ((uint16_t)(fine + 1249) > 1873u)
        r_assert_err(NULL, ADV_POST_ASSERT_FILE, 1886);

    while (fine < 0) {
        fine += 625;
        clock = (clock - 1u) & 0x0fffffffu;
    }

    adv_write8(msg + 53, 1);
    adv_write8(msg + 0, (uint8_t)adv_id);
    adv_write8(msg + 1, 0);

    const uint8_t *env = lld_adv_env[adv_id];
    uint8_t field54 = 1;
    if ((adv_read16(env + 116) & 16u) != 0) {
        const uint16_t status =
            adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 4);
        field54 = (uint8_t)((status >> 5) & 1u);
    }
    adv_write8(msg + 54, field54);

    env = lld_adv_env[adv_id];
    adv_write8(msg + 56,
               adv_read16(env + 120) != 0 ? adv_read8(env + 134) : 0);

    adv_write16(msg + 2, adv_read16(packet + 12));
    adv_write16(msg + 4, adv_read16(packet + 14));
    adv_write16(msg + 6, adv_read16(packet + 16));
    adv_write8(msg + 8, adv_read8(packet + 18));
    adv_write8(msg + 27, adv_read8(packet + 19));
    adv_write16(msg + 28, adv_read16(packet + 20));
    adv_write16(msg + 30, adv_read16(packet + 22));
    adv_write16(msg + 32, adv_read16(packet + 24));
    adv_write16(msg + 34, adv_read16(packet + 26));
    adv_post_memcpy(msg + 36, packet + 28, 5);

    const uint8_t packed = adv_read8(packet + 33);
    adv_write8(msg + 41, packed & 31u);
    adv_write8(msg + 42, packed >> 5);
    adv_post_memcpy(msg + 9, addr_at_9, 6);
    adv_post_memcpy(msg + 15, addr_at_15, 6);
    adv_post_memcpy(msg + 21, addr_at_21, 6);

    adv_write32(msg + 48, clock);
    adv_write16(msg + 44, (uint16_t)fine);
    adv_write8(msg + 55, (uint8_t)flag);
    adv_write8(msg + 52, (uint8_t)
        (adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 6) >> 14));
    r_ke_msg_send(msg);

    const uint32_t final_status =
        adv_read16(r_emi_get_mem_addr_by_offset(0x1000) + desc + 4);
    const uint32_t timestamp =
        (uint32_t)(((uint64_t)clock * 625u + (uint32_t)fine) >> 1);
    return r_ble_log_internal_x2(0x40a000deu, timestamp,
                                 (index << 24) | (adv_id << 16) | final_status);
}
