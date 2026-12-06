/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "net80211/osi_funcs.h"
#include "pp/pm.h"

extern uint8_t g_mesh_is_started;

extern uint32_t ppCheckTxIdle(uint32_t);
extern void wifi_rf_phy_disable(uint32_t);
extern void wifi_gpio_debug(uint32_t, uint32_t);

typedef uint32_t pm_word_t __attribute__((__may_alias__));
typedef uint32_t (*osi_query_t)(uint32_t);
typedef void (*osi_action_t)(uint32_t);

#define PM_BYTES ((volatile uint8_t *)(void *)&g_pm)
#define PM_OFFSET(field) offsetof(struct pm, field)
#define OSI_ENTRY(field) \
    (((void *volatile *)(void *)g_osi_funcs_p) \
        [offsetof(struct wifi_osi_funcs, field) / sizeof(void *)])

#ifndef __riscv
static inline uint32_t pm_final_gpio_debug(void) { wifi_gpio_debug(5, 1); return 0; }
#else /* __riscv */
static inline uint32_t pm_final_gpio_debug(void)
{
    /* The original tail call leaves the callee's raw a0 as the result. */
    register uint32_t a0 __asm__("a0") = 5;
    register uint32_t a1 __asm__("a1") = 1;

    __asm__ volatile (
        "call wifi_gpio_debug"
        : "+r"(a0), "+r"(a1)
        :
        : "ra", "a2", "a3", "a4", "a5", "a6", "a7",
          "t0", "t1", "t2", "t3", "t4", "t5", "t6", "memory"
    );
    return a0;
}
#endif /* __riscv */

uint32_t pm_disconnected_sleep(void)
{
    uint32_t result = ppCheckTxIdle(1);

    if (result != 0) {
        result = ((osi_query_t)OSI_ENTRY(_coex_status_get))(result);
        if (result == 0 || PM_BYTES[PM_OFFSET(wifi_slice)] != 0)
            return result;
    }

    if (*(const pm_word_t *)(PM_BYTES + PM_OFFSET(wake_refs)) != 0 ||
        g_mesh_is_started != 0)
        return result;

    ((osi_action_t)OSI_ENTRY(_coex_wifi_release))(1);
    ((osi_action_t)OSI_ENTRY(_coex_wifi_release))(38);
    wifi_rf_phy_disable(0);

    PM_BYTES[PM_OFFSET(disconnected_state)] = PM_DISCONNECTED_ASLEEP;
    wifi_gpio_debug(3, 0);
    wifi_gpio_debug(4, 1);
    return pm_final_gpio_debug();
}
