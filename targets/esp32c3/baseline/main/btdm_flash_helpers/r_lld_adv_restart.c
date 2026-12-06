/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t reserved_0[4];
    uint32_t base_time;
    uint8_t reserved_8[80];
    uint32_t restart_time;
    uint8_t reserved_92[24];
    uint16_t flags;
    uint8_t reserved_118[2];
    uint16_t restart_duration;
    uint8_t reserved_122[12];
    uint8_t restart_state;
} lld_adv_restart_env_t;

typedef struct {
    uint8_t reserved_0[20];
    void (*interrupt_disable)(void);
    uint32_t (*interrupt_restore)(void);
} lld_adv_restart_osi_t;

_Static_assert(sizeof(void *) == 4, "Requires RV32 ILP32");
_Static_assert(offsetof(lld_adv_restart_env_t, base_time) == 4, "base_time");
_Static_assert(offsetof(lld_adv_restart_env_t, restart_time) == 88, "restart_time");
_Static_assert(offsetof(lld_adv_restart_env_t, flags) == 116, "flags");
_Static_assert(offsetof(lld_adv_restart_env_t, restart_duration) == 120, "duration");
_Static_assert(offsetof(lld_adv_restart_env_t, restart_state) == 134, "state");
_Static_assert(offsetof(lld_adv_restart_osi_t, interrupt_disable) == 20, "disable");
_Static_assert(offsetof(lld_adv_restart_osi_t, interrupt_restore) == 24, "restore");

extern const lld_adv_restart_osi_t *volatile r_osi_funcs_p;
extern volatile lld_adv_restart_env_t *volatile lld_adv_env[];

extern void r_ble_log_internal_x2(uint32_t event, uint32_t time, uint32_t data);
extern void r_assert_err(const char *condition, const char *file, uint32_t line);

/*
 * Bind this symbol to lld_adv.o's .LC0 when linking the replacement.
 * The supplied disassembly identifies the literal but does not show its bytes.
 */
extern const char r_lld_adv_restart_assert_file[] __asm__("w59_lld_adv_LC0");

uint32_t r_lld_adv_restart(uint32_t activity_id, uint32_t delay,
                           uint32_t duration)
{
    r_osi_funcs_p->interrupt_disable();

    volatile lld_adv_restart_env_t *env = lld_adv_env[activity_id];

    if (env == NULL) {
        r_assert_err(NULL, r_lld_adv_restart_assert_file, UINT32_C(0xec8));
    } else {
        const uint16_t flags = env->flags;
        env->restart_state = 0;
        env->restart_duration = (uint16_t)duration;

        uint32_t time = UINT32_MAX;
        if ((flags & UINT16_C(8)) != 0) {
            time = (env->base_time + UINT32_C(0x1000)) & UINT32_C(0x0fffffff);
        } else if (delay != 0) {
            time = (env->base_time + (delay << 5)) & UINT32_C(0x0fffffff);
        }

        env->restart_time = time;
        r_ble_log_internal_x2(UINT32_C(0x400000f2), time,
                              (duration << 24) | (activity_id << 16) | delay);
    }

    /* The original reloads the table and forwards the restore slot's a0. */
    return r_osi_funcs_p->interrupt_restore();
}
