/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_param.h"
#include "phy/phy_funcs.h"


extern void rf_cal_data_recovery(uint32_t, uint32_t, uint32_t);
extern void get_iq_value(int8_t *, uint16_t, uint32_t);

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef int32_t (*phy_diff_fn)(int32_t);

static inline uint16_t load_u16(const void *p)
{
    return *(const volatile alias_u16 *)p;
}

static inline void store_u16(void *p, uint16_t value)
{
    *(volatile alias_u16 *)p = value;
}

static inline uint8_t load_u8(const void *p)
{
    return *(const volatile uint8_t *)p;
}

static inline int8_t load_s8(const void *p)
{
    return *(const volatile int8_t *)p;
}

static inline void store_u8(void *p, uint8_t value)
{
    *(volatile uint8_t *)p = value;
}

static void copy_halfwords(uint8_t *dst, const uint8_t *src, unsigned count)
{
    for (unsigned i = 0; i < count; ++i)
        store_u16(dst + 2 * i, load_u16(src + 2 * i));
}

static void copy_bytes(uint8_t *dst, const uint8_t *src, unsigned count)
{
    for (unsigned i = 0; i < count; ++i)
        store_u8(dst + i, load_u8(src + i));
}

/* Byte address of a phy_param field in the reference image. */
#define REF(field) (ref + offsetof(struct phy_param, field))

#define COUNT_DIFFERENCE(count, lhs, rhs)                         \
    do {                                                         \
        struct phy_funcs *table_ = *(struct phy_funcs *volatile *)&g_phyFuns;          \
        int32_t lhs_ = (lhs);                                    \
        int32_t rhs_ = (rhs);                                    \
        phy_diff_fn fn_ = (phy_diff_fn)((void *volatile *)table_)[64]; \
        if (fn_(lhs_ - rhs_) > 4)                                \
            ++(count);                                           \
    } while (0)

uint32_t phy_rfcal_data_check_value(uint32_t recovery_arg,
                                   uint32_t data_addr,
                                   uint32_t check)
{
    uint8_t *data = (uint8_t *)(uintptr_t)data_addr;
    const uint8_t *ref = (const uint8_t *)&phy_param;

    if (check == 0) {
        rf_cal_data_recovery(recovery_arg, data_addr, check);

        copy_halfwords(data,      REF(txdc), 20);
        copy_halfwords(data + 40, REF(bt_txdc), 12);
        copy_halfwords(data + 64, REF(txiq),  6);
        store_u16(data + 76, load_u16(REF(bt_txiq)));
        copy_bytes(data + 78, REF(wifi_cal_atten), 3);
        copy_bytes(data + 81, REF(bt_cal_atten), 3);
        copy_bytes(data + 84, REF(cct), 9);
        return 0;
    }

    uint16_t count = 0;

    for (unsigned i = 0; i < 40; i += 8) {
        COUNT_DIFFERENCE(count, load_u16(data + i),
                               load_u16(REF(txdc) + i));
        COUNT_DIFFERENCE(count, load_u16(data + i + 2),
                               load_u16(REF(txdc) + 2 + i));
    }

    for (unsigned i = 0; i < 24; i += 8) {
        COUNT_DIFFERENCE(count, load_u16(data + 40 + i),
                               load_u16(REF(bt_txdc) + i));
        COUNT_DIFFERENCE(count, load_u16(data + 42 + i),
                               load_u16(REF(bt_txdc) + 2 + i));
    }

    _Alignas(uint32_t) int8_t data_iq[4];
    _Alignas(uint32_t) int8_t ref_iq[4];

    for (unsigned i = 0; i < 2; ++i) {
        get_iq_value(data_iq, load_u16(data + 64 + 2 * i), 0);
        get_iq_value(ref_iq, load_u16(REF(txiq) + 2 * i), 0);
        COUNT_DIFFERENCE(count, load_s8(data_iq), load_s8(ref_iq));
        COUNT_DIFFERENCE(count, load_s8(data_iq + 1), load_s8(ref_iq + 1));
    }

    for (unsigned i = 0; i < 4; ++i) {
        get_iq_value(data_iq, load_u16(data + 68 + 2 * i), 1);
        get_iq_value(ref_iq, load_u16(REF(rxiq) + 2 * i), 1);
        COUNT_DIFFERENCE(count, load_s8(data_iq), load_s8(ref_iq));
        COUNT_DIFFERENCE(count, load_s8(data_iq + 1), load_s8(ref_iq + 1));
    }

    get_iq_value(data_iq, load_u16(data + 76), 0);
    get_iq_value(ref_iq, load_u16(REF(bt_txiq)), 0);
    COUNT_DIFFERENCE(count, load_s8(data_iq), load_s8(ref_iq));
    COUNT_DIFFERENCE(count, load_s8(data_iq + 1), load_s8(ref_iq + 1));

    for (unsigned i = 0; i < 3; ++i)
        COUNT_DIFFERENCE(count, load_s8(data + 78 + i),
                               load_s8(REF(wifi_cal_atten) + i));

    for (unsigned i = 0; i < 3; ++i)
        COUNT_DIFFERENCE(count, load_s8(data + 81 + i),
                               load_s8(REF(bt_cal_atten) + i));

    for (unsigned i = 0; i < 9; ++i)
        COUNT_DIFFERENCE(count, load_u8(data + 84 + i),
                               load_u8(REF(cct) + i));

    return count;
}

#undef COUNT_DIFFERENCE
#undef REF
