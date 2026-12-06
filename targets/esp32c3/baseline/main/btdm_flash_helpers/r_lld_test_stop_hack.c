/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

struct osi_function_table {
    uint32_t reserved[5];
    void (*enter_critical)(void);
    void (*exit_critical)(void);
};

struct rf_function_table {
    uint32_t reserved;
    void (*control)(_Bool);
};

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(struct osi_function_table, enter_critical) == 20,
               "Unexpected OSI enter callback offset");
_Static_assert(offsetof(struct osi_function_table, exit_critical) == 24,
               "Unexpected OSI exit callback offset");
_Static_assert(offsetof(struct rf_function_table, control) == 4,
               "Unexpected RF callback offset");

extern const volatile struct osi_function_table *volatile r_osi_funcs_p;
extern const volatile struct rf_function_table rwip_rf;
extern volatile unsigned char *volatile lld_test_env;

extern void r_ble_log_internal_x1(uint32_t code, uint32_t value);
extern void r_sch_arb_remove(void *element, _Bool flag);
extern void *r_ke_msg_alloc(uint16_t id, uint16_t dest, uint16_t src,
                           uint16_t length);
extern uintptr_t r_emi_get_mem_addr_by_offset(uint32_t offset);
extern void r_ke_msg_send(void *message);
extern void r_lld_test_cleanup(uint8_t argument);

uint8_t r_lld_test_stop_hack(void)
{
    r_osi_funcs_p->enter_critical();

    volatile unsigned char *env = lld_test_env;
    uint8_t result = 12;

    if (env != NULL) {
        uint32_t log_state = env[42];
        uint32_t log_mode = env[38];
        r_ble_log_internal_x1(UINT32_C(0x40060165),
                             (log_state << 8) | log_mode);

        rwip_rf.control(1);

        volatile uint32_t *const control =
            (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031000);
        *control = *control & UINT32_C(0xffffbfff);

        uint8_t state = env[42];
        if (state == 0) {
            r_sch_arb_remove((void *)env, 0);
            *(volatile uint32_t *)(uintptr_t)UINT32_C(0x600310d0) = 0;

            void *message = r_ke_msg_alloc(522, 0, 255, 4);
            volatile unsigned char *bytes = message;
            bytes[0] = 0;

            uint16_t count = 0;
            if (env[38] == 0) {
                uintptr_t base = r_emi_get_mem_addr_by_offset(1024);
                count = *(const volatile uint16_t *)(base + 74);
            }
            *(volatile uint16_t *)(bytes + 2) = count;

            r_ke_msg_send(message);
            r_lld_test_cleanup(0);
        } else if (state == 1) {
            *control = *control | UINT32_C(0x04000000);
            env[42] = 2;
        }
        result = 0;
    }

    r_osi_funcs_p->exit_critical();
    return result;
}
