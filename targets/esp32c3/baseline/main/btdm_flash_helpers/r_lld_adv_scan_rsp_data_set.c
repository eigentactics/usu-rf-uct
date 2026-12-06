/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uintptr_t lld_adv_env[];
extern volatile uintptr_t r_osi_funcs_p;
extern volatile int32_t g_bt_plf_log_level;

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern uintptr_t r_bt_rf_coex_st_param_get(uint32_t);
extern int ets_printf(const char *, ...);
extern void r_assert_err(const char *, const char *, int);
extern uintptr_t r_lld_adv_ext_chain_construct(uint32_t);
extern uintptr_t r_ble_util_buf_adv_tx_free(uint32_t);
extern uintptr_t r_ble_util_buf_adv_tx_free_in_isr(uint32_t);

/*
 * The listing gives relocations to .LC0 and .LC4, but not their bytes.
 * Supply these two symbols with exact copies of the respective strings
 * from lld_adv.o; the original .LC labels are local to that object.
 */
extern const char lld_adv_scan_rsp_lc0[] __asm__("w59_lld_adv_LC0");
extern const char lld_adv_scan_rsp_lc4[] __asm__("w59_lld_adv_LC4");

typedef uint32_t (*osi_callback_t)(void);
typedef uint16_t __attribute__((__may_alias__)) halfword_t;

static inline uint32_t load16(uintptr_t addr)
{
    return *(volatile halfword_t *)addr;
}

static inline void store16(uintptr_t addr, uint32_t value)
{
    *(volatile halfword_t *)addr = (uint16_t)value;
}

static inline uint32_t load8(uintptr_t addr)
{
    return *(volatile unsigned char *)addr;
}

static inline uintptr_t descriptor_addr(uint32_t offset)
{
    return r_emi_get_mem_addr_by_offset(0x1400u) + offset;
}

/* Word-sized arguments and result represent the RV32 argument registers. */
uintptr_t r_lld_adv_scan_rsp_data_set(uint32_t activity, uint32_t length,
                                     uint32_t data, uint32_t replace,
                                     uint32_t in_isr)
{
    const uintptr_t env = lld_adv_env[activity];
    uint32_t old_data = 0;
    uintptr_t result;

    r_ble_log_internal_x2(0x40c000ddu,
                          (activity << 16) | (in_isr << 24) | data,
                          (length << 8) | replace);

    const uint32_t index = (uint8_t)(activity * 9u);
    if (load16(env + 116u) & 0x10u) {
        const uint32_t desc = 14u * (uint8_t)(index + 1u);
        uint32_t word;
        uintptr_t coex;

        if (replace)
            old_data = load16(descriptor_addr(desc + 4u));

        word = load16(descriptor_addr(desc + 2u));
        store16(descriptor_addr(desc + 2u), (word & 0xfff0u) | 4u);

        word = load16(descriptor_addr(desc + 2u));
        word = (word & 0xffu) | ((uint32_t)(uint8_t)(length + 6u) << 8);
        store16(descriptor_addr(desc + 2u), word);

        store16(descriptor_addr(desc + 4u), data);

        word = load16(descriptor_addr(desc));
        store16(descriptor_addr(desc),
                (word & 0x8000u) | (0x1400u + 14u * index));

        coex = r_bt_rf_coex_st_param_get(2u);
        result = coex;
        if (coex != 0) {
            const uint32_t field_offset = desc + 10u;
            uint32_t field;

            if (g_bt_plf_log_level > 2) {
                const uint32_t arg2 = load8(coex + 5u);
                const uint32_t arg1 = load8(coex + 4u);
                ets_printf(lld_adv_scan_rsp_lc4, (int)arg1, (int)arg2);
            }

            field = load8(coex + 5u) << 8;
            if (field & 0xf000u)
                r_assert_err(0, lld_adv_scan_rsp_lc0, 831);

            word = load16(descriptor_addr(field_offset));
            store16(descriptor_addr(field_offset), (word & 0xf0ffu) | field);

            field = load8(coex + 4u) << 12;
            word = load16(descriptor_addr(field_offset));
            result = descriptor_addr(field_offset);
            store16(result, (word & 0xefffu) | field);
        }
    } else {
        const uintptr_t osi = r_osi_funcs_p;
        const osi_callback_t callback =
            *(osi_callback_t volatile *)(osi + 136u);
        const uint32_t value = callback();
        const uint32_t word = load16(env + 118u);

        store16(env + 118u, (word & 0xf000u) | (value & 0x0fffu));

        if (replace) {
            const uint32_t desc = 14u * (uint8_t)(index + 2u);
            old_data = load16(descriptor_addr(desc + 4u));
        }

        const uint32_t chain = load8(env + 135u);
        store16(env + 132u, length);
        store16(env + 128u, data);
        result = r_lld_adv_ext_chain_construct(chain);
    }

    if (replace && old_data != 0) {
        if (in_isr)
            return r_ble_util_buf_adv_tx_free_in_isr(old_data);
        return r_ble_util_buf_adv_tx_free(old_data);
    }

    return result;
}
