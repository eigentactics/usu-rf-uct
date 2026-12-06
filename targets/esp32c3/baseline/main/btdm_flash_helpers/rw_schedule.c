/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint32_t reserved_0_16[5];
    void (*interrupt_disable)(void);
    void (*interrupt_restore)(void);
    uint32_t reserved_28_48[6];
    int32_t (*sem_take)(void *, uint32_t);
    int32_t (*sem_give)(void *);
    uint32_t reserved_60_152[24];
    void (*wakeup_callback)(void);
} rw_osi_table;

_Static_assert(offsetof(rw_osi_table, interrupt_disable) == 20, "OSI layout");
_Static_assert(offsetof(rw_osi_table, interrupt_restore) == 24, "OSI layout");
_Static_assert(offsetof(rw_osi_table, sem_take) == 52, "OSI layout");
_Static_assert(offsetof(rw_osi_table, sem_give) == 56, "OSI layout");
_Static_assert(offsetof(rw_osi_table, wakeup_callback) == 156, "OSI layout");

extern const volatile rw_osi_table *volatile r_osi_funcs_p;
extern void *volatile g_waking_sleeping_sem;
extern volatile uint32_t btdm_pwr_state;

extern void r_rwip_schedule(void);
extern uint8_t r_rwip_sleep(void);
extern void r_ble_log_internal_x2(uint32_t, uint32_t, uint32_t);

void rw_schedule(void)
{
    volatile const uint32_t *const status_reg =
        (volatile const uint32_t *)(uintptr_t)UINT32_C(0x60042000);
    const volatile rw_osi_table *osi;
    void *sem;
    void (*wakeup_callback)(void);

    r_rwip_schedule();

    osi = r_osi_funcs_p;
    sem = g_waking_sleeping_sem;
    if (osi->sem_take(sem, 0) != 0) {
        r_osi_funcs_p->interrupt_disable();
        (void)r_rwip_sleep();
        r_osi_funcs_p->interrupt_restore();

        osi = r_osi_funcs_p;
        sem = g_waking_sleeping_sem;
        (void)osi->sem_give(sem);
    }

    if (btdm_pwr_state != 1)
        return;

    while ((*status_reg & UINT32_C(0x8000)) == 0) {
    }

    wakeup_callback = r_osi_funcs_p->wakeup_callback;
    if (wakeup_callback != NULL)
        wakeup_callback();

    r_osi_funcs_p->interrupt_disable();
    if (btdm_pwr_state == 1)
        btdm_pwr_state = 2;
    r_osi_funcs_p->interrupt_restore();

    uint32_t state = btdm_pwr_state;
    uint32_t status = *status_reg;
    r_ble_log_internal_x2(UINT32_C(0x200b0242), status, state);
}
