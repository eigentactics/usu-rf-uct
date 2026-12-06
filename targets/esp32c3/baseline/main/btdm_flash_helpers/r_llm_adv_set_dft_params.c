/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

extern unsigned char *volatile p_llm_env;
extern unsigned char *volatile bt_rf_coex_hooks_p;

extern void r_assert_err(const char *, const char *, int);
extern void *r_ke_msg_alloc(uint16_t, uint16_t, uint16_t, uint16_t);
extern uintptr_t r_ble_log_internal_x1(uintptr_t, uint32_t);

/* Keep the external memset call even with compiler builtins enabled. */
extern void *llm_adv_memset(void *, int, size_t) __asm__("memset");

/*
 * Bind this symbol to the original .LC0 assertion string when linking.
 * The disassembly gives its relocation but not its address or contents.
 */
extern const char r_llm_adv_set_dft_params_lc0[] __asm__("w59_llm_adv_LC0");

typedef uintptr_t (*coex_callback)(uint32_t, uint32_t, void *);

static inline uint8_t load8(uintptr_t address)
{
    return *(const volatile unsigned char *)address;
}

static inline uint16_t load16(uintptr_t address)
{
    return *(const volatile alias_u16 *)address;
}

static inline uint32_t load32(uintptr_t address)
{
    return *(const volatile alias_u32 *)address;
}

static inline void store8(uintptr_t address, uint8_t value)
{
    *(volatile unsigned char *)address = value;
}

static inline void store16(uintptr_t address, uint16_t value)
{
    *(volatile alias_u16 *)address = value;
}

static inline void store32(uintptr_t address, uint32_t value)
{
    *(volatile alias_u32 *)address = value;
}

/* The original leaves the last logging or coexistence call's a0 intact. */
uintptr_t r_llm_adv_set_dft_params(uint32_t activity)
{
    const uint32_t offset = activity * UINT32_C(68);
    uintptr_t env = (uintptr_t)p_llm_env;

    if (load32(load32(env + 8) + offset) != 0)
        r_assert_err(NULL, r_llm_adv_set_dft_params_lc0, 0xcdf);

    env = (uintptr_t)p_llm_env;
    uintptr_t slot = load32(env + 8) + offset;
    void *allocated = r_ke_msg_alloc(0, 0, 0, 26);
    store32(slot, (uint32_t)(uintptr_t)allocated);

    env = (uintptr_t)p_llm_env;
    const uintptr_t params = load32(load32(env + 8) + offset);

    store8(params, 0xff);
    store16(params + 2, 19);
    store16(params + 4, 0x0800);
    store16(params + 8, 8);
    store16(params + 10, 7);
    store16(params + 6, 0);
    store8(params + 12, 0);
    llm_adv_memset((void *)(params + 13), 0, 6);
    store16(params + 20, 383);
    store8(params + 19, 0);
    store16(params + 22, 256);
    store16(params + 24, 0);

    slot = load32(env + 8) + offset;
    store32(slot + 4, load32(env + 12));
    store16(slot + 8, load16(env + 16));
    store8(slot + 64, 1);

    uintptr_t result =
        r_ble_log_internal_x1(UINT32_C(0x404e01c4), activity | UINT32_C(0x100));

    const uintptr_t hooks = (uintptr_t)bt_rf_coex_hooks_p;
    if (hooks != 0) {
        const uintptr_t callback = load32(hooks + 4);
        if (callback != 0) {
            uint32_t event[3];
            const uintptr_t event_address = (uintptr_t)event;

            store32(event_address + 4, 0);
            store32(event_address + 8, 0);
            const uint32_t byte7 = load8(params + 7);
            const uint32_t byte8 = load8(params + 8);
            store32(event_address, (byte7 << 16) | (byte8 << 8) | byte7);
            store8(event_address + 4, load8(params + 10));

            result = ((coex_callback)callback)(activity, 0, event);
        }
    }

    return result;
}
