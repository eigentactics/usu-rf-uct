/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_ble_util_buf_env;
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t (*rx_buffer_check_fn)(uint32_t, uint32_t);
typedef void (*rx_buffer_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*rx_pool_init_fn)(void *, void *, uint32_t, uint32_t);

uint32_t r_ble_util_data_rx_buf_reset(void)
{
    const uint8_t *initial_env = p_ble_util_buf_env;
    int index = (int)initial_env[442] - 1;

    for (; index >= 0; --index) {
        uint8_t *env = p_ble_util_buf_env;
        uint16_t offset = (uint16_t)(0x7805u + ((uint32_t)index << 10));
        *(uint16_t *)(env + 196 + 8 * index) = offset;

        void **platform = r_plf_funcs_p;
        uint32_t length = (uint32_t)*(const uint16_t *)(env + 440) + 13u;
        rx_buffer_check_fn check = (rx_buffer_check_fn)platform[49];

        if (check((uint32_t)offset - 5u, length) != 0u) {
            rx_buffer_assert_fn report = (rx_buffer_assert_fn)r_plf_funcs_p[2];
            report(0u, "ble_util_buf.c", 256u);
        }
    }

    uint8_t *env = p_ble_util_buf_env;
    void **modules = r_modules_funcs_p;
    uint32_t count = env[442];
    rx_pool_init_fn init = (rx_pool_init_fn)modules[15];

    return init(env + 8, env + 192, 8u, count);
}
