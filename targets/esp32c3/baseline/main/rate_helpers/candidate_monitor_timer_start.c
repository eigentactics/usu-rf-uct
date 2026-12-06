/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t g_mesh_self_organized;
extern uint32_t g_mesh_is_root;
extern uint32_t g_log_level;
extern uint32_t g_mesh_topology;
extern uint8_t g_mesh_ie[58];
extern void *g_mesh_chain;
extern uint8_t g_mesh_cfg_switch_parent[20];
extern void **g_osi_funcs_p;

extern uint8_t candidate_monitor_timer[20];
extern uint16_t s_monitor_parent_config;
extern uint32_t s_first_short_time_retries;
extern uint32_t s_monitor_timer_interval;

extern uint32_t mesh_disable_parent_switch_monitor(uint32_t, uint32_t);
extern void candidate_monitor_timer_stop(void);
extern uint32_t esp_mesh_set_parent_monitor_config(const uint16_t *);
extern uint32_t ic_get_random(void);
extern const char *mesh_ie_type2str(unsigned);

typedef uint32_t (*timer_arm_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*log_timestamp_fn)(void);
typedef void (*log_write_fn)(unsigned, const char *, const char *, ...);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t candidate_monitor_timer_start(void);

/*
 * The retail entry point consumes incoming a0 and a1 despite the supplied
 * void prototype. Bind a two-argument C definition to the same ELF symbol
 * so those registers are captured as arguments on RV32 ILP32.
 */
uint32_t candidate_monitor_timer_start_rv32(uint32_t event, uint32_t switched)
    __asm__("candidate_monitor_timer_start");

uint32_t candidate_monitor_timer_start_rv32(uint32_t event, uint32_t switched)
{
    uint32_t result = event;
    uint32_t interval;

    if (*(const unsigned char *)&g_mesh_self_organized == 0 ||
        *(const unsigned char *)&g_mesh_is_root != 0) {
        return mesh_disable_parent_switch_monitor(event, switched);
    }

    switch (event) {
    case 9:
    case 32:
    case 41:
        if (switched != 0) {
            s_first_short_time_retries = 3;
        } else {
            *(volatile uint32_t *)&s_monitor_timer_interval = 0;
            *(volatile uint32_t *)&s_first_short_time_retries = 0;
        }
        break;

    case 14:
    case 46:
        if (s_monitor_timer_interval > UINT32_C(0x11e1a2ff)) {
            s_monitor_parent_config = UINT16_C(0x0100);
            result = esp_mesh_set_parent_monitor_config(&s_monitor_parent_config);
            s_first_short_time_retries = 0;
        }
        break;
    }

    if (((const unsigned char *)&s_monitor_parent_config)[1] == 0)
        return result;

    candidate_monitor_timer_stop();

    uint32_t retries = s_first_short_time_retries;
    if ((int32_t)retries <= 2) {
        s_first_short_time_retries = retries + 1;
        interval = (ic_get_random() & UINT32_C(0x007fffff))
                 + UINT32_C(0x0044aa20);
    } else {
        int32_t threshold;
        __builtin_memcpy(&threshold, g_mesh_cfg_switch_parent + 4,
                         sizeof threshold);
        if (threshold >= -119)
            s_monitor_parent_config = 1;

        (void)esp_mesh_set_parent_monitor_config(&s_monitor_parent_config);
        interval = (ic_get_random() & UINT32_C(0x07ffffff))
                 + UINT32_C(0x11e1a300);
    }

    if (g_log_level > 2) {
        void **osi = g_osi_funcs_p;
        if (osi != 0) {
            log_write_fn log_write = (log_write_fn)osi[83];
            if (log_write != 0) {
                static const char tag[] = "mesh";
                uint32_t timestamp = ((log_timestamp_fn)osi[85])();
                int layer;
                int additional_capacity;

                if (g_mesh_topology == 0) {
                    layer = g_mesh_ie[15];
                    additional_capacity = g_mesh_ie[14];
                } else {
                    const unsigned char *chain =
                        (const unsigned char *)&g_mesh_chain;
                    layer = *(const volatile alias_u16 *)(chain + 2);
                    additional_capacity = *(const volatile alias_u16 *)chain;
                }

                const char *type = mesh_ie_type2str(g_mesh_ie[7]);
                int logged_retries = (int32_t)s_first_short_time_retries;
                const char *reason = event != 9 ? "" :
                    switched != 0 ? "switch connected" : "normal connected";

                log_write(3, tag,
                          "I (%d) %s: %d<arm>parent monitor, my layer:%d"
                          "(cap:%d)(%s), interval:%dms, retries:%d<%s>\n",
                          (int32_t)timestamp, tag, 2004, layer,
                          layer + additional_capacity, type,
                          (int)(interval >> 10), logged_retries, reason);
            }
        }
    }

    result = ((timer_arm_fn)g_osi_funcs_p[60])(candidate_monitor_timer,
                                              interval, 0);
    s_monitor_timer_interval = interval;
    return result;
}
