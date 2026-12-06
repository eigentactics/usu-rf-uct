/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_rw_init_sem[];
extern uint8_t g_rw_controller_task_handle[];
extern uint8_t g_rw_schd_queue[];
extern void *g_waking_sleeping_sem;
extern void *btdm_env_p;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

extern void *sdk_cfg_priv_opts;
/* The instruction reads byte 9 of the symbol itself, not of its pointee. */
extern const uint8_t sdk_cfg_priv_opts_bytes[] __asm__("sdk_cfg_priv_opts");

extern void r_intc_deinit(void);
extern uint32_t btdm_funcs_table_destroy(void);

typedef void *pointer_word __attribute__((__may_alias__));
typedef void (*release_fn)(void *);
typedef void (*action_fn)(void);
typedef void *(*context_fn)(void);

static inline pointer_word *word_at(void *base, size_t byte_offset)
{
    return (pointer_word *)((unsigned char *)base + byte_offset);
}

static inline void release_handle(pointer_word *slot, size_t osi_index)
{
    void *handle = *slot;

    if (handle != NULL) {
        ((release_fn)r_osi_funcs_p[osi_index])(handle);
        *slot = NULL;
    }
}

uint32_t btdm_controller_deinit_internal(void)
{
    release_handle(word_at(g_rw_init_sem, 0), 10);
    release_handle(word_at(g_rw_controller_task_handle, 0), 26);
    release_handle(&g_waking_sleeping_sem, 10);

    void **plf = r_plf_funcs_p;
    if (plf != NULL) {
        void *context = ((context_fn)plf[62])();
        if (*word_at(context, 8) != NULL) {
            release_fn release_sem = (release_fn)r_osi_funcs_p[10];

            context = ((context_fn)r_plf_funcs_p[62])();
            release_sem(*word_at(context, 8));

            context = ((context_fn)r_plf_funcs_p[62])();
            *word_at(context, 8) = NULL;
        }
    }

    release_handle(word_at(g_rw_schd_queue, 0), 20);
    r_intc_deinit();

    void **ip = r_ip_funcs_p;
    if (ip != NULL) {
        ((action_fn)ip[144])();
        ((action_fn)r_ip_funcs_p[307])();
        ((action_fn)r_ip_funcs_p[56])();
        ((action_fn)r_ip_funcs_p[16])();
    }

    plf = r_plf_funcs_p;
    if (plf != NULL && sdk_cfg_priv_opts_bytes[9] != 0)
        ((action_fn)plf[18])();

    void *env = btdm_env_p;
    if (env != NULL) {
        const size_t offsets[] = {0, 8, 16, 24, 36};

        for (size_t i = 0; i < sizeof offsets / sizeof offsets[0]; ++i) {
            void *allocation = *word_at(env, offsets[i]);

            if (allocation != NULL) {
                ((release_fn)r_osi_funcs_p[31])(allocation);
                *word_at(btdm_env_p, offsets[i]) = NULL;
            }
            env = btdm_env_p;
        }

        if (env != NULL) {
            ((release_fn)r_osi_funcs_p[31])(env);
            btdm_env_p = NULL;
        }
    }

    return btdm_funcs_table_destroy();
}
