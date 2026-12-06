/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char ke_env[];
extern void *r_co_list_pop_front(void *list);
extern void r_ke_msg_free(void *msg);
extern void r_ke_free(void *ptr);

uintptr_t r_ke_flush(void)
{
    void *entry;

    while ((entry = r_co_list_pop_front(ke_env)) != 0)
        r_ke_msg_free(entry);

    while ((entry = r_co_list_pop_front(ke_env + 0x08)) != 0)
        r_ke_msg_free(entry);

    while ((entry = r_co_list_pop_front(ke_env + 0x10)) != 0)
        r_ke_free(entry);

    /* The final pop leaves zero in the RV32 return register. */
    return 0;
}
