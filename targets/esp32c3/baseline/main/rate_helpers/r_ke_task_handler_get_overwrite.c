/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;

extern int llm_scan_period_to_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int llm_rpa_renew_to_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_adv_rep_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_sync_start_req_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_per_adv_rx_end_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_scan_end_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_adv_end_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_acl_rx_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);
extern int lld_con_estab_ind_handler_hack(uint16_t, const void *, uint16_t, uint16_t);

typedef uint32_t (*handler_lookup_fn)(uint16_t, uint16_t);

static inline uint16_t load_le16(const unsigned char *p)
{
    return (uint16_t)((uint16_t)p[0] | ((uint16_t)p[1] << 8));
}

uint32_t r_ke_task_handler_get_overwrite(void *msg)
{
    const unsigned char *p = msg;
    const uint16_t id = load_le16(p + 4);

    switch (id) {
    case 3:
        return (uint32_t)(uintptr_t)llm_scan_period_to_handler_hack;
    case 6:
        return (uint32_t)(uintptr_t)llm_rpa_renew_to_handler_hack;
    case 513:
        return (uint32_t)(uintptr_t)lld_adv_rep_ind_handler_hack;
    case 515:
        return (uint32_t)(uintptr_t)lld_sync_start_req_handler_hack;
    case 517:
        return (uint32_t)(uintptr_t)lld_per_adv_rx_end_ind_handler_hack;
    case 518:
        return (uint32_t)(uintptr_t)lld_scan_end_ind_handler_hack;
    case 519:
        return (uint32_t)(uintptr_t)lld_adv_end_ind_handler_hack;
    case 525:
        return (uint32_t)(uintptr_t)lld_acl_rx_ind_handler_hack;
    case 531:
        return (uint32_t)(uintptr_t)lld_con_estab_ind_handler_hack;
    default: {
        void **modules = r_modules_funcs_p;
        const uint16_t dest = load_le16(p + 6);
        handler_lookup_fn lookup = (handler_lookup_fn)modules[91];
        return lookup(id, dest);
    }
    }
}
