/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * The disassembly identifies three string literals but does not include
 * their bytes. Supply these arrays from lld_adv.o's .LC0, .LC2, and .LC3,
 * respectively, including their terminating NULs. The original .LC labels
 * are local to that object and cannot serve as external link symbols.
 */
extern const char lld_adv_data_set_lc0[] __asm__("w59_lld_adv_LC0");
extern const char lld_adv_data_set_lc2[] __asm__("w59_lld_adv_LC2");
extern const char lld_adv_data_set_lc3[] __asm__("w59_lld_adv_LC3");

extern unsigned char *lld_adv_env[];
extern int32_t g_bt_plf_log_level;

struct adv_osi_table {
    unsigned char reserved[136];
    uint32_t (*random_word)(void);
};
extern const struct adv_osi_table *r_osi_funcs_p;

extern void r_ble_log_internal_x2(uint32_t event, uint32_t word1,
                                  uint32_t word2);
extern unsigned char *r_emi_get_mem_addr_by_offset(uint32_t offset);
extern const unsigned char *r_bt_rf_coex_st_param_get(uint32_t state);
extern int ets_printf(const char *format, ...);
extern void r_assert_err(const char *condition, const char *file, int line);
extern void r_lld_adv_ext_chain_construct(uint8_t activity);
extern void r_ble_util_buf_adv_tx_free(uint16_t buffer);
extern void r_ble_util_buf_adv_tx_free_in_isr(uint16_t buffer);

static uint16_t load_halfword(const unsigned char *base, uint32_t offset)
{
    return *(const volatile uint16_t *)(base + offset);
}

static void store_halfword(unsigned char *base, uint32_t offset, uint16_t value)
{
    *(volatile uint16_t *)(base + offset) = value;
}

static uint16_t descriptor_read(uint32_t offset)
{
    return load_halfword(r_emi_get_mem_addr_by_offset(0x1400u), offset);
}

static void descriptor_write(uint32_t offset, uint16_t value)
{
    store_halfword(r_emi_get_mem_addr_by_offset(0x1400u), offset, value);
}

/* The original has no defined value in a0 on return; its interface is void. */
void r_lld_adv_adv_data_set(uint32_t activity, uint32_t length,
                           uint32_t buffer, uint32_t release_old,
                           uint32_t in_isr)
{
    unsigned char *env = lld_adv_env[activity];
    uint16_t old_buffer = 0;

    r_ble_log_internal_x2(0x40c000dcu,
                          (in_isr << 24) | (activity << 16) | buffer,
                          (length << 8) | release_old);

    uint32_t index = (uint8_t)(activity * 9u);
    if (load_halfword(env, 116u) & 0x10u) {
        uint32_t descriptor = index * 14u;

        if (release_old)
            old_buffer = descriptor_read(descriptor + 4u);

        uint16_t header = descriptor_read(descriptor + 2u);
        header = (uint16_t)((header & 0xffu) |
                            ((uint32_t)(uint8_t)(length + 6u) << 8));
        descriptor_write(descriptor + 2u, header);
        descriptor_write(descriptor + 4u, (uint16_t)buffer);

        uint32_t state = (load_halfword(env, 116u) & 4u) ? 3u : 2u;
        const unsigned char *params = r_bt_rf_coex_st_param_get(state);
        if (params != 0) {
            if (g_bt_plf_log_level > 2) {
                int byte5 = params[5];
                int byte4 = params[4];
                ets_printf(state == 3u ? lld_adv_data_set_lc2
                                       : lld_adv_data_set_lc3,
                           byte4, byte5);
            }

            uint32_t shifted = (uint32_t)params[5] << 8;
            if (shifted & 0xf000u)
                r_assert_err(0, lld_adv_data_set_lc0, 831);

            uint32_t offset = descriptor + 10u;
            uint16_t coex = descriptor_read(offset);
            descriptor_write(offset, (uint16_t)((coex & 0xf0ffu) | shifted));

            shifted = (uint32_t)params[4] << 12;
            coex = descriptor_read(offset);
            /* The second mask clears bit 12 only, not the whole high nibble. */
            descriptor_write(offset, (uint16_t)((coex & 0xefffu) | shifted));
        }
    } else {
        uint32_t random = r_osi_funcs_p->random_word();
        uint16_t field = load_halfword(env, 118u);
        store_halfword(env, 118u,
                       (uint16_t)((field & 0xf000u) | (random & 0xfffu)));

        if (release_old)
            old_buffer = descriptor_read((uint8_t)(index + 1u) * 14u + 4u);

        uint8_t chain_activity = ((const volatile unsigned char *)env)[135];
        store_halfword(env, 130u, (uint16_t)length);
        store_halfword(env, 126u, (uint16_t)buffer);
        r_lld_adv_ext_chain_construct(chain_activity);
    }

    if (release_old && old_buffer != 0) {
        if (in_isr)
            r_ble_util_buf_adv_tx_free_in_isr(old_buffer);
        else
            r_ble_util_buf_adv_tx_free(old_buffer);
    }
}
