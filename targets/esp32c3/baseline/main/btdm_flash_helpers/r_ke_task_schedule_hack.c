/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef uint32_t word_t __attribute__((__may_alias__));

typedef uintptr_t (*osi_hook_t)(void);
typedef osi_hook_t osi_slot_t __attribute__((__may_alias__));
typedef int32_t (*task_handler_t)(uint16_t, void *, uint16_t, uint16_t);

extern const unsigned char *volatile r_osi_funcs_p;
extern unsigned char ke_env[];

extern void *r_co_list_pop_front(void *list);
extern void r_co_list_push_back(void *list, void *node);
extern int32_t r_ke_is_free(void *msg);
extern task_handler_t r_ke_task_handler_get_overwrite(void *msg);
extern void r_ke_task_handler_pre(void *msg);
extern void r_ke_msg_free(void *msg);
extern void r_ke_event_clear(uint32_t event);
extern void r_assert_param(uint32_t a, uint32_t b, const char *file,
                           uint32_t line);
extern void r_assert_warn(uint32_t a, uint32_t b, const char *file,
                          uint32_t line);
extern void r_assert_err(uint32_t condition, const char *file, uint32_t line);
extern void r_ble_log_internal_x1(uintptr_t id, const void *arg);

/*
 * The disassembly gives the relocation to .LC0 but not its contents.
 * Bind this symbol to the original .LC0 data when linking the replacement.
 */
extern const char r_ke_task_schedule_hack_lc0[] __asm__("w59_ke_task_LC0");

_Static_assert(sizeof(uintptr_t) == 4, "RV32 ILP32 required");
_Static_assert(sizeof(osi_hook_t) == 4, "32-bit function pointers required");

static inline osi_hook_t osi_hook_at(size_t offset)
{
    const unsigned char *table = r_osi_funcs_p;
    return *(const osi_slot_t *)(const void *)(table + offset);
}

static inline uint16_t msg_halfword(const unsigned char *msg, size_t offset)
{
    return *(const halfword_t *)(const void *)(msg + offset);
}

uintptr_t r_ke_task_schedule_hack(void)
{
    (void)osi_hook_at(20)();
    unsigned char *msg = r_co_list_pop_front(ke_env);
    (void)osi_hook_at(24)();

    if (msg != NULL) {
        *(word_t *)(void *)msg = UINT32_MAX;

        if (r_ke_is_free(msg) != 0) {
            uint16_t dest = msg_halfword(msg, 6);
            uint16_t id = msg_halfword(msg, 4);
            r_assert_param(id, dest, r_ke_task_schedule_hack_lc0, 177);
        } else {
            task_handler_t handler = r_ke_task_handler_get_overwrite(msg);

            if (handler == NULL) {
                uint16_t dest = msg_halfword(msg, 6);
                uint16_t id = msg_halfword(msg, 4);
                r_assert_warn(id, dest, r_ke_task_schedule_hack_lc0, 184);
                r_ke_msg_free(msg);
            } else {
                r_ke_task_handler_pre(msg);

                uint16_t src = msg_halfword(msg, 8);
                uint16_t dest = msg_halfword(msg, 6);
                uint16_t id = msg_halfword(msg, 4);

                switch (handler(id, msg + 12, dest, src)) {
                case 0:
                    r_ke_msg_free(msg);
                    break;
                case 1:
                    break;
                case 2:
                    r_co_list_push_back(ke_env + 8, msg);
                    r_ble_log_internal_x1(UINT32_C(0x404a0239), msg);
                    break;
                default:
                    r_assert_err(0, r_ke_task_schedule_hack_lc0, 220);
                    break;
                }
            }
        }
    }

    (void)osi_hook_at(20)();
    if (*(const word_t *)(const void *)ke_env == 0)
        r_ke_event_clear(3);

    return osi_hook_at(24)();
}
