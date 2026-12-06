/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 register-level interface: the result is the word left in a0.
 * In particular, the end and terminal assertion paths forward a0 from
 * their callees, even if a higher-level caller treats this ISR as void.
 */
extern unsigned char * volatile lld_adv_env[];
extern const volatile uint8_t rwip_priority[];

extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);
extern uint32_t r_assert_err(uint32_t, const char *, uint32_t);
extern uint32_t r_lld_adv_end_hack(uint32_t, uint32_t, uint32_t);
extern void r_sch_arb_remove(void *, uint32_t);
extern uint32_t r_sch_arb_insert(void *);

/*
 * The listing identifies the assertion string by relocation, not by its
 * contents. The link must expose lld_adv.o's local .LC0 under this name.
 */
extern const char adv_assert_file[] __asm__("w59_lld_adv_LC0");

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

#define U8(base, offset)  (*(volatile uint8_t *)((base) + (offset)))
#define U16(base, offset) (*(volatile alias_u16 *)((base) + (offset)))
#define U32(base, offset) (*(volatile alias_u32 *)((base) + (offset)))

uint32_t r_lld_adv_frm_skip_isr(uint32_t handle, uint32_t timestamp)
{
    unsigned char *env = lld_adv_env[handle];
    uint32_t result;

    if (env == 0)
        return r_assert_err(0, adv_assert_file, 0xbe6);

    uint32_t state = U8(env, 137);
    r_ble_log_internal_x2(UINT32_C(0x404000ed), timestamp,
                         (state << 8) | handle);

    state = U8(env, 137);
    if ((uint8_t)(state - 1u) > 1u)
        (void)r_assert_err(0, adv_assert_file, 0xb9b);

    if (U8(env, 137) == 2u)
        return r_lld_adv_end_hack(handle, 1, 0);

    if (U8(env, 149) != 0 && U32(env, 56) == timestamp) {
        void *element = env + 52;
        r_sch_arb_remove(element, 1);

        uint32_t previous = U32(env, 96);
        uint32_t interval = U32(env, 100);
        if (((timestamp - previous) & UINT32_C(0x0fffffff)) >=
            (interval << 1)) {
            uint8_t priority = U8(env, 74);
            uint8_t increment = rwip_priority[0x11];
            U32(env, 96) = timestamp;
            U8(env, 74) = (uint8_t)(priority + increment);
        }

        result = r_sch_arb_insert(element);
        if (result != 0) {
            if (U32(env, 88) != UINT32_MAX)
                return r_lld_adv_end_hack(U8(env, 135), 1, 60);
            return r_assert_err(0, adv_assert_file, 0xbb8);
        }
    } else {
        r_sch_arb_remove(env, 1);

        if ((U16(env, 116) & 8u) != 0) {
            uint8_t priority = U8(env, 22);
            uint8_t increment = rwip_priority[0x0f];
            U8(env, 22) = (uint8_t)(priority + increment);
        } else {
            uint32_t previous = U32(env, 92);
            uint32_t interval = U32(env, 100);
            if (((timestamp - previous) & UINT32_C(0x0fffffff)) >=
                (interval << 1)) {
                uint8_t priority = U8(env, 22);
                uint8_t increment = rwip_priority[0x0d];
                U8(env, 22) = (uint8_t)(priority + increment);
                U32(env, 92) = U32(env, 4);
            }
        }

        result = r_sch_arb_insert(env);
        if (result != 0) {
            if (U8(env, 149) != 0)
                return result;
            if (U32(env, 88) != UINT32_MAX)
                return r_lld_adv_end_hack(U8(env, 135), 1, 60);
            return r_assert_err(0, adv_assert_file, 0xbda);
        }
    }

    U8(env, 137) = 0;
    return result;
}
