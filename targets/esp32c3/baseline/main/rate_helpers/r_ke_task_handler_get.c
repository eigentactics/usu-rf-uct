/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_task_env[];
extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*ke_task_report_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*ke_handler_search_fn)(uint32_t, uint32_t, uint32_t);

static inline uint32_t load_le16(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

static inline uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

uint32_t r_ke_task_handler_get(uint32_t msg_id, uint32_t task_id)
{
    static const char source_file[] = "ke_task.c";
    uint32_t task_type = task_id & UINT32_C(0xff);

    if (task_type > 30) {
        ke_task_report_fn report =
            (ke_task_report_fn)(uintptr_t)r_plf_funcs_p[3];
        report(msg_id, task_type, source_file, 337);
    }

    const uint8_t *desc =
        (const uint8_t *)(uintptr_t)load_le32(ke_task_env + 4 * task_type);
    uint32_t instance_count = load_le16(desc + 8);
    if (instance_count == 0)
        return 0;

    uint32_t instance = task_id >> 8;
    if (instance >= instance_count) {
        ke_task_report_fn report =
            (ke_task_report_fn)(uintptr_t)r_plf_funcs_p[3];
        report(task_id, msg_id, source_file, 345);

        if (instance >= load_le16(desc + 8))
            return 0;
    }

    uint32_t handlers = load_le32(desc);
    if (handlers == 0)
        return 0;

    uint32_t handler_count = load_le16(desc + 10);
    ke_handler_search_fn search =
        (ke_handler_search_fn)(uintptr_t)r_modules_funcs_p[81];
    return search(msg_id, handlers, handler_count);
}
