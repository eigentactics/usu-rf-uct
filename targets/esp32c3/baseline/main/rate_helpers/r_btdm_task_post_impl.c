/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern uint8_t g_rw_schd_queue[];
extern uint8_t g_bt_plf_log_level[];
extern int ets_printf(const char *, ...);

typedef void *(*alloc_fn)(size_t);
typedef void (*free_fn)(void *);
typedef uint32_t (*queue_send_fn)(void *, const void *, uint32_t);
typedef const uint8_t *(*get_context_fn)(void);
typedef void (*notify_fn)(void *);

static inline uint32_t load_word(const void *address)
{
    uint32_t value;
    __builtin_memcpy(&value, address, sizeof value);
    return value;
}

uint32_t r_btdm_task_post_impl(uint32_t task, uint32_t event,
                               uint32_t source, uint32_t length,
                               void *wait_arg)
{
    uint32_t result = 0;

    if (((UINT32_C(0x2f84) >> (task & 31u)) & 1u) != 0) {
        uint32_t message[2] = {
            (task & 0xffu) | ((event & 0xffu) << 8),
            source
        };

        if (source != 0 && (int32_t)length > 0) {
            message[0] |= UINT32_C(0x80000000);
            void *copy = ((alloc_fn)r_osi_funcs_p[29])((size_t)length);
            message[1] = (uint32_t)(uintptr_t)copy;
            if (copy == NULL) {
                result = (uint32_t)-2;
                goto notify;
            }
            memcpy(copy, (const void *)(uintptr_t)source, (size_t)length);
        }

        void *queue = (void *)(uintptr_t)load_word(g_rw_schd_queue);
        uint32_t sent = ((queue_send_fn)r_osi_funcs_p[21])(
            queue, message, 0u - (uint32_t)(uintptr_t)wait_arg);

        if (wait_arg != NULL && sent != 1u) {
            if ((int32_t)load_word(g_bt_plf_log_level) > 0)
                ets_printf("Send Queue Failed\n");

            ((free_fn)r_osi_funcs_p[31])((void *)(uintptr_t)message[1]);
            result = (uint32_t)-3;
        }
    }

notify:
    {
        notify_fn notify_task = (notify_fn)r_osi_funcs_p[14];
        const uint8_t *context = ((get_context_fn)r_plf_funcs_p[62])();
        notify_task((void *)(uintptr_t)load_word(context + 8));
    }
    return result;
}
