/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

/* Use a non-builtin C name so both copies remain external calls. */
extern void *copy_bytes(void *, const void *, size_t) __asm__("memcpy");

typedef uint8_t *env_pointer_t __attribute__((__may_alias__));
typedef uint16_t halfword_t __attribute__((__may_alias__));
typedef void *pointer_word_t __attribute__((__may_alias__));

typedef const uint8_t *(*get_config_fn)(void);
typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*init_proc_fn)(void *, uint32_t, uint32_t);
typedef void (*send_msg_fn)(void *);
typedef void (*send_status_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_hci_le_start_enc_cmd_handler(void *arg0, uint32_t arg1,
                                       uint32_t arg2)
{
    const uint32_t link_id = (uint32_t)(uintptr_t)arg0;
    const uint8_t *const cmd = (const uint8_t *)(uintptr_t)arg1;
    const volatile env_pointer_t *const slot =
        (const volatile env_pointer_t *)
            ((uintptr_t)llc_env + (link_id << 2));
    uint8_t *const env = *slot;
    uint8_t *current;
    const uint8_t *config;
    uint32_t status = 12;

    config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    if (link_id >= config[13])
        goto done;

    current = *slot;
    if (current == NULL || (current[68] & 3u) == 3u ||
        (*(const halfword_t *)(env + 66) & 1u) == 0)
        goto done;

    status = 26;
    config = ((get_config_fn)r_plf_funcs_p[56 / 4])();
    if (link_id >= config[13])
        goto done;

    current = *slot;
    if (current == NULL || (current[48] & 1u) == 0)
        goto done;

    if ((env[69] & 8u) != 0) {
        status = 58;
    } else {
        const uint32_t task = (link_id << 8) | 1u;
        uint8_t *msg = ((alloc_msg_fn)r_modules_funcs_p[200 / 4])(
            265, task, task, 60);

        status = 0;
        msg[4] = 3;
        ((init_proc_fn)r_ip_funcs_p[1668 / 4])(msg, link_id, 0);
        *(pointer_word_t *)msg = r_ip_funcs_p[1432 / 4];

        copy_bytes(msg + 8, cmd + 2, 8);
        *(halfword_t *)(msg + 56) = *(const halfword_t *)(cmd + 10);
        copy_bytes(msg + 16, cmd + 12, 16);
        msg[58] = (uint8_t)((*(const halfword_t *)(env + 66) >> 5) & 1u);

        ((send_msg_fn)r_modules_funcs_p[224 / 4])(msg);
        env[69] |= 8u;
    }

done:
    ((send_status_fn)r_ip_funcs_p[1588 / 4])(link_id, arg2, status);
    return 0;
}
