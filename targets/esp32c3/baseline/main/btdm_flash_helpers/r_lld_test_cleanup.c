/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct lld_test_env_layout {
    uint8_t reserved[36];
    uint16_t acl_tx_buffer;
    uint8_t mode;
};

_Static_assert(offsetof(struct lld_test_env_layout, acl_tx_buffer) == 36,
               "unexpected ACL TX buffer offset");
_Static_assert(offsetof(struct lld_test_env_layout, mode) == 38,
               "unexpected mode offset");

extern struct lld_test_env_layout *volatile lld_test_env;

extern void r_ble_log_internal_x1(uint32_t tag, uint32_t value);
extern void r_ble_util_buf_acl_tx_free_in_isr(uint16_t buffer);
extern void r_ble_util_buf_acl_tx_free(uint16_t buffer);
extern void r_ke_free(void *ptr);

void r_lld_test_cleanup(uint32_t in_isr)
{
    const volatile struct lld_test_env_layout *env = lld_test_env;
    if (env == NULL)
        return;

    r_ble_log_internal_x1(UINT32_C(0x40060166),
                          (in_isr << 8) | (uint32_t)env->mode);

    if (env->mode == 1) {
        uint16_t buffer = env->acl_tx_buffer;
        if (in_isr != 0)
            r_ble_util_buf_acl_tx_free_in_isr(buffer);
        else
            r_ble_util_buf_acl_tx_free(buffer);
    }

    r_ke_free(lld_test_env);
    lld_test_env = NULL;
}
