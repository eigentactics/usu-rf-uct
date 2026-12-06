/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *bt_mesh_ext_timer_get_user_data(void *timer);
extern void bt_mesh_ext_free(void *ptr);
extern const void *bt_mesh_ext_config_get(void);
extern const void *bt_mesh_ext_funcs_get(void);
extern _Noreturn void __assert_func(const char *file, int line,
                                    const char *func, const char *expr);

typedef uintptr_t abi_word __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

/* The disassembly shows three argument registers and forwards the
 * callback's a0 unchanged. Use ABI words for the unknown source types. */
typedef uintptr_t (*timeout_callback)(uintptr_t, uintptr_t, uintptr_t);
typedef timeout_callback alias_callback __attribute__((__may_alias__));

uintptr_t receive_blob_timeout(void *timer)
{
    unsigned char *state = bt_mesh_ext_timer_get_user_data(timer);

    if (!state) {
        /* assert(state) at ./models/mbt_srv.c:850, as in both retail builds. */
        __assert_func("./models/mbt_srv.c", 850, __func__, "state");
    }

    uintptr_t allocation = *(const volatile abi_word *)(state + 72);
    *(volatile unsigned char *)(state + 54) = 5;
    bt_mesh_ext_free((void *)allocation);
    *(volatile alias_u16 *)(state + 76) = 0;

    const unsigned char *config = bt_mesh_ext_config_get();
    uintptr_t selector = *(const volatile unsigned char *)(config + 117);
    const unsigned char *funcs = bt_mesh_ext_funcs_get();

    uintptr_t context = *(const volatile abi_word *)state;
    timeout_callback callback = *(const volatile alias_callback *)(funcs + 740);
    return callback(selector, context, 0);
}
