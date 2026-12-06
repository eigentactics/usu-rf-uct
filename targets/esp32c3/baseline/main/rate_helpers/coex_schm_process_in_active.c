/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t coex_schm_btdm_env[12];
extern uint8_t g_bt_plf_log_level[];
extern void **r_osi_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;
extern int ets_printf(const char *, ...);
extern uint32_t coex_schm_ble_scan_stop(void);

typedef uint32_t word_alias_t __attribute__((__may_alias__));

/*
 * The table entries have no C prototypes here. Forward the live RV32
 * argument registers without having to guess which ones each entry uses.
 */
static inline uint64_t call_rv32(void *entry, uint32_t lo, uint32_t hi)
{
    register uint32_t a0 __asm__("a0") = lo;
    register uint32_t a1 __asm__("a1") = hi;

    __asm__ volatile (
        "jalr ra, 0(%[entry])"
        : "+r"(a0), "+r"(a1)
        : [entry] "r"(entry)
        : "ra", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );

    return ((uint64_t)a1 << 32) | a0;
}

uint32_t coex_schm_process_in_active(void)
{
    void *get_request = ((void *volatile *)r_osi_funcs_p)[200 / 4];
    volatile uint8_t *env = coex_schm_btdm_env;
    env[7] = 0;

    const volatile uint8_t *request =
        ((const volatile uint8_t *(*)(void))get_request)();
    if (request == 0)
        return 0;

    uint64_t clock = call_rv32(r_modules_funcs_p[708 / 4],
                               (uint32_t)(uintptr_t)request, 0);
    uint32_t duration = request[0];
    uint64_t first = call_rv32(r_osi_funcs_p[196 / 4],
                               (uint32_t)clock, (uint32_t)(clock >> 32));
    uint64_t second = call_rv32(r_osi_funcs_p[192 / 4],
                                (uint32_t)first, (uint32_t)(first >> 32));

    uint32_t result = (uint32_t)second;
    uint32_t product = duration * result * (uint32_t)first;
    *(volatile word_alias_t *)(env + 8) =
        ((uint32_t)clock + 2u * (product / 625u)) & UINT32_C(0x0fffffff);

    uint32_t log_level = *(const volatile word_alias_t *)g_bt_plf_log_level;
    if ((int32_t)log_level > 3) {
        unsigned byte2 = request[2];
        unsigned byte3 = request[3];
        result = (uint32_t)ets_printf("SCHM PROC %02x %02x, %p\n",
                                     byte3, byte2, (void *)request);
    }

    if ((request[2] & 0x20u) != 0) {
        uint64_t platform = call_rv32(r_plf_funcs_p[240 / 4], result, 0);
        result = (uint32_t)platform;
        const volatile uint8_t *state =
            (const volatile uint8_t *)(uintptr_t)result;

        if (state[35] != 0) {
            return (uint32_t)call_rv32((void *)coex_schm_ble_scan_stop,
                                        result, (uint32_t)(platform >> 32));
        }
    }

    return result;
}
