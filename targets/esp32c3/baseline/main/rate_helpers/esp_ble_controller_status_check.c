/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *p_llm_env;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t g_scan_forever[];
extern uint8_t g_adv_delay_dis[];
extern uint8_t privacy_en[];

extern uint32_t lld_phy_coded_500k_get(void);
extern uint32_t ble_ll_rand_addr_check(void);
extern uint32_t lld_le_pkt_err_state_check(void);
extern uint32_t lld_fixed_ch_idx_state_check(void);
extern uint32_t lld_dtm_is_ongoing(void);

/* Use the external symbol even when the compiler recognizes memcmp. */
extern int controller_memcmp(const void *, const void *, size_t)
    __asm__("memcmp");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef const uint8_t *(*get_ptr_fn)(void);
typedef const uint8_t *(*get_ptr_u32_fn)(uint32_t);

static uint8_t load_u8(const uint8_t *p)
{
    return *(const volatile uint8_t *)p;
}

static uint16_t load_u16(const uint8_t *p)
{
    return *(const volatile alias_u16 *)p;
}

static uint32_t load_u32(const uint8_t *p)
{
    return *(const volatile alias_u32 *)p;
}

uint32_t esp_ble_controller_status_check(void)
{
    uint32_t status = 0;

    for (uint32_t i = 0; ; i = (i + 1u) & 0xffu) {
        const uint8_t *config = ((get_ptr_fn)r_plf_funcs_p[14])();
        if (i >= load_u8(config + 13))
            break;

        const uint8_t *env = p_llm_env;
        const uint8_t *entries = (const uint8_t *)(uintptr_t)load_u32(env + 8);
        uint32_t bit = load_u8(entries + 68u * i + 64u) & 31u;
        uint32_t flag = UINT32_C(1) << bit;
        status |= flag & UINT32_C(0xfffffbac);
    }

    const uint8_t *env = p_llm_env;
    for (uint32_t offset = 45; offset < 165; offset += 10) {
        uint8_t flags = load_u8(env + offset);
        if (flags == 0)
            continue;
        if (flags & 2u)
            status |= UINT32_C(0x00020000);
        if (flags & 4u)
            status |= UINT32_C(0x00000002);
        break;
    }

    for (uint32_t i = 0; i < 10; ++i) {
        const uint8_t *entries =
            ((get_ptr_u32_fn)r_plf_funcs_p[47])(UINT32_C(0xc60));
        if ((load_u16(entries + 52u * i) & 0x8000u) != 0 && i != 0) {
            status |= UINT32_C(0x00040000);
            break;
        }
    }

    if (load_u8(g_scan_forever) != 0)
        status |= UINT32_C(0x00080000);
    if (load_u8(g_adv_delay_dis) != 0)
        status |= UINT32_C(0x00100000);
    if (lld_phy_coded_500k_get() != 0)
        status |= UINT32_C(0x00200000);

    const uint8_t *options = ((get_ptr_fn)r_ip_funcs_p[581])();
    if (options != NULL) {
        if (load_u8(options) != 0)
            status |= UINT32_C(0x00400000);
        if (load_u32(options + 16) != 0)
            status |= UINT32_C(0x00800000);
        if (load_u32(options + 20) != 0)
            status |= UINT32_C(0x01000000);
        if (load_u16(options + 32) == 1)
            status |= UINT32_C(0x02000000);
        if (load_u16(options + 24) != 0)
            status |= UINT32_C(0x04000000);

        _Alignas(4) const uint8_t zero[6] = {0};
        if (controller_memcmp(options + 2, zero, sizeof zero) != 0)
            status |= UINT32_C(0x08000000);
    }

    if (ble_ll_rand_addr_check() != 0)
        status |= UINT32_C(0x10000000);
    if (lld_le_pkt_err_state_check() != 0)
        status |= UINT32_C(0x20000000);
    if (lld_fixed_ch_idx_state_check() != 0)
        status |= UINT32_C(0x40000000);
    if (load_u8(privacy_en) == 0)
        status |= UINT32_C(0x80000000);
    if (lld_dtm_is_ongoing() != 0)
        status |= UINT32_C(0x00000001);

    return status;
}
