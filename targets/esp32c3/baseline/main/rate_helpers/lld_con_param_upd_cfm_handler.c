/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef const uint8_t *env_pointer __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef const uint8_t *(*config_getter)(void);
typedef uint32_t (*procedure_getter)(uint32_t, uint32_t);
typedef void (*assert_callback)(uint32_t, uint32_t, const char *, uint32_t);
typedef void (*procedure_callback)(uint32_t, uint32_t, uint32_t);
typedef void (*confirmation_callback)(uint32_t, uint32_t);

uint32_t lld_con_param_upd_cfm_handler(void *message_id,
                                     uint32_t message_parameter,
                                     uint32_t source_id)
{
    const uint32_t link_id = source_id >> 8;
    const env_pointer volatile *const slot =
        (const env_pointer volatile *)(const void *)(llc_env + 4u * link_id);
    const uint8_t *const saved_env = *slot;

    (void)message_id;
    (void)message_parameter;

    const uint8_t *config = ((config_getter)r_plf_funcs_p[56 / 4])();
    if (link_id >= config[13])
        return 0;

    const uint8_t *current_env = *slot;
    if (current_env == 0 || (current_env[68] & 3u) == 3u)
        return 0;

    if (((procedure_getter)r_ip_funcs_p[1656 / 4])(link_id, 0) != 5u &&
        ((procedure_getter)r_ip_funcs_p[1656 / 4])(link_id, 1) != 5u) {
        assert_callback report = (assert_callback)r_plf_funcs_p[12 / 4];
        uint32_t local = ((procedure_getter)r_ip_funcs_p[1656 / 4])(link_id, 0);
        uint32_t remote = ((procedure_getter)r_ip_funcs_p[1656 / 4])(link_id, 1);
        report(local, remote, "llc_con_upd.c", 1720);
    }

    uint32_t local = ((procedure_getter)r_ip_funcs_p[1656 / 4])(link_id, 0);
    void **ip = r_ip_funcs_p;

    if (local == 5u) {
        ((procedure_callback)ip[1524 / 4])(link_id, 4, 0);
    } else if (((procedure_getter)ip[1656 / 4])(link_id, 1) == 5u) {
        ((procedure_callback)r_ip_funcs_p[1536 / 4])(link_id, 10, 0);
    }

    if (saved_env != 0) {
        config = ((config_getter)r_plf_funcs_p[240 / 4])();
        if (config[32] != 0) {
            uint16_t value = *(const alias_u16 *)(const void *)(saved_env + 62);
            ((confirmation_callback)r_ip_funcs_p[1556 / 4])(link_id, value);
        }
    }

    return 0;
}
