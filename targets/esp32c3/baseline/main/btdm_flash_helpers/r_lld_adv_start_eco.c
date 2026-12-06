/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* g_ble_ext_config, .LANCHOR0 of lld_adv.o, exported by the archive rewrite. */
extern unsigned char adv_anchor[] __asm__("w59_lld_adv_LANCHOR0");
/* "lld_adv.c", .LC0 of lld_adv.o. */
extern const char lld_adv_assert_file[] __asm__("w59_lld_adv_LC0");

extern unsigned char *lld_adv_env[];
extern void llm_ext_adv_get_own_addr(uint32_t activity, uint32_t addr_type,
                                    void *params);
extern uint32_t r_lld_adv_start(uint32_t activity, void *params);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ble_log_internal_x2(uint32_t tag, uint32_t word1, uint32_t word2);
extern uintptr_t r_sdk_config_get_opts_ext(void);
extern uint32_t llm_csa_get(void);
extern void lld_rpa_renew_start(uint32_t own_addr_type);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define EM_CS     0x0400u
#define EM_TXDESC 0x1400u

static uint16_t em_read16(uint32_t region, uint32_t offset)
{
    return *(const volatile alias_u16 *)(r_emi_get_mem_addr_by_offset(region) + offset);
}

static void em_write16(uint32_t region, uint32_t offset, uint16_t value)
{
    *(volatile alias_u16 *)(r_emi_get_mem_addr_by_offset(region) + offset) = value;
}

/*
 * The body of r_lld_adv_start_hook for mode 0 (retail: the local cold tail
 * r_lld_adv_start_hook.part.0, which the archive rewrite removes). The eco
 * wrapper calls it directly, so it is reproduced here rather than reached
 * through the global hook.
 */
static void adv_start_hook(uint32_t activity, void *params)
{
    const unsigned char *p = params;
    const volatile alias_u16 *ext_cfg = (const volatile alias_u16 *)adv_anchor;
    unsigned char *const *slot = &lld_adv_env[activity];

    uint16_t aa_lo = ext_cfg[8];                    /* g_ble_ext_config + 16 */
    if (aa_lo != 0 && ext_cfg[9] != 0 && *slot != 0) {
        uint32_t cs = 90u * activity;
        em_write16(EM_CS, cs + 12u, aa_lo);
        uint16_t aa_hi = ext_cfg[9];                /* g_ble_ext_config + 18 */
        em_write16(EM_CS, cs + 14u, aa_hi);
    }

    uint8_t desc = (uint8_t)(9u * activity);
    const unsigned char *opts = (const unsigned char *)r_sdk_config_get_opts_ext();
    if (*(const volatile unsigned char *)(opts + 24) == 0 &&
        (*(const volatile alias_u16 *)(p + 24) & 0x10u) != 0) {
        uint32_t off0 = 14u * desc + 2u;
        uint16_t v = em_read16(EM_TXDESC, off0);
        em_write16(EM_TXDESC, off0, (uint16_t)(v & ~0x20u));
        uint32_t off1 = 14u * (uint8_t)(desc + 1u) + 2u;
        v = em_read16(EM_TXDESC, off1);
        em_write16(EM_TXDESC, off1, (uint16_t)(v & ~0x20u));
    }

    const unsigned char *env = *slot;
    uint32_t csa = llm_csa_get();
    uint8_t count = (*(const volatile alias_u16 *)(env + 116) & 0x10u) != 0
                        ? 2u : *(const volatile unsigned char *)(env + 146);

    if (csa != 0) {
        uint32_t bits = (uint32_t)(uint8_t)(csa - 1u) << 5;
        uint32_t off = 126u * activity + 2u;
        for (uint8_t i = 0; i != count; ++i, off += 14u) {
            if ((bits & ~0x20u) != 0)
                r_assert_err(0, lld_adv_assert_file, 354);
            uint16_t v = em_read16(EM_TXDESC, off);
            em_write16(EM_TXDESC, off, (uint16_t)((v & ~0x20u) | bits));
        }
    }

    lld_rpa_renew_start(*(const volatile unsigned char *)(p + 30));

    for (uint8_t i = 0; i != count; ++i) {
        uint8_t idx = (uint8_t)(desc + i);
        uint32_t off = 14u * idx;
        uint16_t lo = em_read16(EM_TXDESC, off + 2u);
        uint16_t hi = em_read16(EM_TXDESC, off + 6u);
        r_ble_log_internal_x2(UINT32_C(0x40c000d7), ((uint32_t)hi << 16) | lo, idx);
    }
}

uint32_t r_lld_adv_start_eco(uint32_t activity, void *params)
{
    const unsigned char *p = params;

    if (*(const volatile unsigned char *)adv_anchor != 0)
        *(volatile alias_u32 *)(adv_anchor + 12) = 0;

    uint32_t addr_type = *(const volatile unsigned char *)(p + 30);
    llm_ext_adv_get_own_addr(activity, addr_type, params);

    uint32_t status = r_lld_adv_start(activity, params);
    adv_start_hook(activity, params);

    uint32_t param24 = *(const volatile alias_u16 *)(p + 24);
    uint32_t offset = activity * UINT32_C(90);

    uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
    uint32_t entry20 = *(const volatile alias_u16 *)(base + offset + 20);

    base = r_emi_get_mem_addr_by_offset(1024);
    uint32_t entry44 = *(const volatile alias_u16 *)(base + offset + 44);

    r_ble_log_internal_x2(UINT32_C(0x400000d8),
                          (entry20 << 16) | param24,
                          (status << 24) | (activity << 16) | entry44);

    return status;
}
