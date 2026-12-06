/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

/* The archive's literals (lld_adv.o): .LC0, .LC3 in .rodata.r_lld_adv_adv_data_set.str1.4
 * at +0x20, .LC5 in .rodata.r_lld_adv_start_init_evt_param.str1.4. */
#define LLD_ADV_LC0 "lld_adv.c"
#define LLD_ADV_LC3 "TX PTI [LDC ADV] [EN%d] [%d] \n"
#define LLD_ADV_LC5 "TX PTI [LDC] [EN%d] [%d] \n"

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(p, n)  (*(volatile uint8_t *)((uintptr_t)(p) + (n)))
#define U16(p, n) (*(volatile alias_u16 *)((uintptr_t)(p) + (n)))
#define U32(p, n) (*(volatile alias_u32 *)((uintptr_t)(p) + (n)))

extern uint8_t *lld_adv_env[];
extern uint8_t *p_lld_env;
extern const uint8_t rwip_priority[];
extern const uint8_t one_bits[];
extern const uint8_t sdk_cfg_priv_opts[];
extern int32_t g_bt_plf_log_level;

struct lld_adv_osi_view {
    uint8_t reserved[136];
    uint32_t (*random_word)(void);
};

extern const struct lld_adv_osi_view *r_osi_funcs_p;

extern void r_lld_adv_evt_canceled_cbk_hack(void);
extern void r_lld_adv_evt_start_cbk(void);
extern void r_lld_adv_aux_evt_canceled_cbk(void);
extern void r_lld_adv_aux_evt_start_cbk(void);

extern const uint8_t *r_sdk_config_get_opts_ext(void);
extern uintptr_t r_lld_adv_ext_chain_construct(uint32_t);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t);
extern const uint8_t *r_bt_rf_coex_st_param_get(uint32_t);

extern void r_lld_adv_adv_data_set_hack(uint32_t, uint32_t, uint32_t,
                                       uint32_t, uint32_t);
extern void r_lld_adv_scan_rsp_data_set_hack(uint32_t, uint32_t, uint32_t,
                                            uint32_t, uint32_t);
extern void r_assert_param(uint32_t, uint32_t, const char *, uint32_t);
extern void r_assert_err(uint32_t, const char *, uint32_t);
extern int ets_printf(const char *, ...);

/* Use a different C identifier so the two memcpy calls remain calls. */
extern void *lld_adv_copy(void *, const void *, size_t) __asm__("memcpy");

enum { DESC_BASE = 0x1400, DESC_STRIDE = 14 };

static uint8_t phy_index(uint8_t phy)
{
    if (phy <= 2 || U8(p_lld_env, 218) == 0)
        return (uint8_t)(phy - 1);
    return phy;
}

static uint16_t desc_read(unsigned offset)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(DESC_BASE);
    return U16(base, offset);
}

static uintptr_t desc_write(unsigned offset, uint16_t value)
{
    uintptr_t base = r_emi_get_mem_addr_by_offset(DESC_BASE);
    U16(base, offset) = value;
    return base;
}

static void apply_coex(unsigned desc, const char *format)
{
    const uint8_t *coex = r_bt_rf_coex_st_param_get(2);
    if (coex == NULL)
        return;

    if (g_bt_plf_log_level > 2) {
        unsigned byte5 = U8(coex, 5);
        unsigned byte4 = U8(coex, 4);
        ets_printf(format, byte4, byte5);
    }

    unsigned high = (unsigned)U8(coex, 5) << 8;
    if (high & 0xf000u)
        r_assert_err(0, LLD_ADV_LC0, 831);

    unsigned offset = desc + 10;
    uint16_t word = desc_read(offset);
    desc_write(offset, (uint16_t)((word & 0xf0ffu) | high));

    unsigned byte4 = U8(coex, 4);
    word = desc_read(offset);
    desc_write(offset, (uint16_t)((word & 0xefffu) | (byte4 << 12)));
}

/* Return the value left in RV32 a0, including on the descriptor path. */
uintptr_t r_lld_adv_start_init_evt_param(uint32_t index, const uint8_t *param)
{
    uint8_t *env = lld_adv_env[index];
    const uint8_t *peer_addr = param + 6;

    U32(env, 32) = (uintptr_t)r_lld_adv_evt_canceled_cbk_hack;
    U32(env, 24) = (uintptr_t)r_lld_adv_evt_start_cbk;
    uint8_t priority = U8(rwip_priority, 12);
    uint8_t increment = U8(rwip_priority, 13);
    U8(env, 135) = (uint8_t)index;
    U8(env, 22) = priority;
    U16(env, 20) = 0x6000u | (increment & 15u);

    uint32_t interval = U32(param, 12);
    U32(env, 28) = 0;
    U32(env, 8) = 0;
    U32(env, 100) = interval;
    U16(env, 116) = U16(param, 24);
    U8(env, 138) = U8(param, 38);
    lld_adv_copy(env + 44, peer_addr, 6);

    U8(env, 139) = U8(param, 30);
    U8(env, 140) = U8(param, 31);
    U8(env, 141) = U8(param, 33);
    U8(env, 143) = U8(param, 35);
    U8(env, 142) = phy_index(U8(param, 34));
    U8(env, 144) = phy_index(U8(param, 36));

    unsigned channels = U8(param, 29);
    unsigned count_hi = U8(one_bits, channels >> 4);
    unsigned count_lo = U8(one_bits, channels & 15u);
    U8(env, 147) = (uint8_t)(count_hi + count_lo);

    uint32_t random = r_osi_funcs_p->random_word();
    uint16_t word = U16(env, 118);
    U16(env, 118) = (word & 0xf000u) | (random & 0x0fffu);

    unsigned sid = U8(param, 37);
    if (sid & 0xf0u)
        r_assert_param(0xf000u, sid, LLD_ADV_LC0, 3170);
    word = U16(env, 118);
    sid = U8(param, 37);
    U16(env, 118) = (uint16_t)((word & 0x0fffu) | (sid << 12));

    U16(env, 120) = U8(param, 28);
    U8(env, 136) = UINT8_MAX;
    U16(env, 130) = U16(param, 20);
    U16(env, 126) = U16(param, 16);
    U16(env, 132) = U16(param, 22);
    U16(env, 128) = U16(param, 18);

    unsigned properties = U16(env, 116);
    if (!(properties & 0x10u)) {
        const uint8_t *opts = r_sdk_config_get_opts_ext();
        if (U8(opts, 24) == 0)
            r_assert_err(0, LLD_ADV_LC0, 3184);

        unsigned has_aux = U8(env, 143) != 0;
        unsigned activity = U8(env, 135);
        U8(env, 149) = (uint8_t)has_aux;
        uintptr_t result = r_lld_adv_ext_chain_construct(activity);

        if (U8(env, 149) != 0) {
            U32(env, 84) = (uintptr_t)r_lld_adv_aux_evt_canceled_cbk;
            U32(env, 76) = (uintptr_t)r_lld_adv_aux_evt_start_cbk;
            priority = U8(rwip_priority, 16);
            U32(env, 80) = 0;
            U8(env, 74) = priority;
            uint32_t duration = U32(env, 16);
            U32(env, 60) = 0;
            U32(env, 68) = duration;
            U16(env, 72) = 0x6000u | (U8(rwip_priority, 17) & 15u);
        }
        return result;
    }

    unsigned primary_index = (uint8_t)(9u * U8(env, 135));
    unsigned primary = DESC_STRIDE * primary_index;
    unsigned secondary = DESC_STRIDE * (uint8_t)(primary_index + 1u);
    unsigned pdu_type = 0;
    unsigned rx_address_bit = 0;
    unsigned per_channel = 1838;

    switch ((uint16_t)(properties - 16u)) {
    case 0:
        pdu_type = 2;
        per_channel = 1458;
        break;
    case 2:
        pdu_type = 6;
        break;
    case 3:
        break;
    case 5:
    case 13:
        pdu_type = 1;
        break;
    default:
        r_assert_err(0, LLD_ADV_LC0, 3241);
        per_channel = 0;
        break;
    }

    if (per_channel != 0) {
        unsigned n = U8(env, 147);
        unsigned overhead = U16(sdk_cfg_priv_opts, 50);
        U32(env, 16) = n * per_channel + overhead - 300u;
        if (pdu_type == 1)
            rx_address_bit = (U8(param, 31) & 1u) << 7;
    }

    unsigned tx_address_bit = (U8(param, 30) & 1u) << 6;
    desc_write(primary + 2,
               (uint16_t)(0x620u | tx_address_bit | rx_address_bit | pdu_type));

    if (U16(env, 116) & 4u) {
        unsigned offset = (uint16_t)(0x2000u + 75u * U8(env, 135));
        uintptr_t address = r_emi_get_mem_addr_by_offset(offset);
        lld_adv_copy((void *)address, peer_addr, 6);
        r_lld_adv_adv_data_set_hack(index, 6, offset, 0, 0);
    } else {
        unsigned length = U16(param, 20);
        if (length != 0) {
            unsigned offset = U16(param, 16);
            r_lld_adv_adv_data_set_hack(index, (uint8_t)length, offset, 0, 0);
        } else {
            desc_write(primary + 4, 0);
            apply_coex(primary, LLD_ADV_LC5);
        }
    }

    tx_address_bit = (U8(param, 30) & 1u) << 6;
    desc_write(secondary + 2, (uint16_t)(4u | tx_address_bit));

    if (!(U16(env, 116) & 4u)) {
        unsigned length = U16(param, 22);
        if (length != 0) {
            unsigned offset = U16(param, 18);
            r_lld_adv_scan_rsp_data_set_hack(index, (uint8_t)length, offset,
                                           0, 0);
        } else {
            word = desc_read(secondary + 2);
            desc_write(secondary + 2, (uint16_t)((word & 0xffu) | 0x600u));
            desc_write(secondary + 4, 0);
            word = desc_read(secondary);
            desc_write(secondary, (uint16_t)((word & 0x8000u) |
                                             (DESC_BASE + primary)));
            apply_coex(secondary, LLD_ADV_LC3);
        }
    }

    if ((U16(env, 116) & 6u) == 2u) {
        word = desc_read(primary);
        desc_write(primary, (uint16_t)((word & 0x8000u) |
                                       (DESC_BASE + secondary)));
        word = desc_read(secondary);
        desc_write(secondary, word & 0x7fffu);
    } else {
        word = desc_read(primary);
        desc_write(primary, word & 0x8000u);
    }

    word = desc_read(primary);
    return desc_write(primary, word & 0x7fffu);
}
