/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern uint32_t ble_acl_data_tx_cb;
extern void **r_plf_funcs_p;
extern void **r_ip_funcs_p;

typedef uint16_t acl_u16 __attribute__((__may_alias__));
typedef uint32_t acl_u32 __attribute__((__may_alias__));

static uint16_t acl_load16(const void *p)
{
    return *(const volatile acl_u16 *)p;
}

static void acl_store16(void *p, uint16_t value)
{
    *(volatile acl_u16 *)p = value;
}

static uint8_t *acl_load_env(const uint8_t *slot)
{
    return (uint8_t *)(uintptr_t)*(const volatile acl_u32 *)slot;
}

uint32_t hci_acl_data_handler(void *arg0, void *arg1, uint32_t dest)
{
    const uint8_t *msg = arg1;
    uint32_t link = dest >> 8;
    const uint8_t *slot = llc_env + 4u * link;
    const uint8_t *(*get_config)(void *, void *, uint32_t) =
        (const uint8_t *(*)(void *, void *, uint32_t))r_plf_funcs_p[56 / 4];
    uint8_t *saved_env = acl_load_env(slot);
    const uint8_t *config = get_config(arg0, arg1, dest);

    if (link < config[13]) {
        const uint8_t *current_env = acl_load_env(slot);
        uint16_t length = acl_load16(msg + 2);
        void **ip = r_ip_funcs_p;

        if (current_env != 0 && (current_env[68] & 3u) != 3u) {
            if (length == 0) {
                if ((acl_load16(msg) & 0x3000u) == 0)
                    saved_env[72] = 1;
                goto complete;
            }

            uint8_t *(*get_desc)(uint32_t) =
                (uint8_t *(*)(uint32_t))ip[200 / 4];
            uint8_t *desc = get_desc(acl_load16(msg + 4));

            length = acl_load16(msg + 2);
            acl_store16(desc + 6, 0);
            if (length > 1023u) {
                void (*report)(uint32_t, uint32_t, const char *, uint32_t) =
                    (void (*)(uint32_t, uint32_t, const char *, uint32_t))
                    r_plf_funcs_p[12 / 4];
                report(1023u, length, "llc_hci.c", 545u);
            }

            uint16_t old_word = acl_load16(desc + 6);
            length = acl_load16(msg + 2);
            uint16_t header = acl_load16(msg);
            /* Retail (llc_hci.o +0xaa..+0xd4) keeps 14 bits of (old & ~1023) | length,
               adds the header's top two bits and clears bits 12..13. */
            uint16_t word = (uint16_t)(
                ((((old_word & 0xfc00u) | length) & 0x3fffu) |
                 (header & 0xc000u)) & 0xcfffu);

            if (saved_env[72] != 0) {
                acl_store16(desc + 6, word);
                saved_env[72] = 0;
            } else {
                acl_store16(desc + 6, (uint16_t)(word | (header & 0x3000u)));
            }

            uint32_t (*submit)(uint32_t, uint8_t *) =
                (uint32_t (*)(uint32_t, uint8_t *))r_ip_funcs_p[816 / 4];
            uint32_t status = submit(link, desc);
            uint32_t callback = ble_acl_data_tx_cb;

            if (callback != 0) {
                void *(*get_data)(uint32_t) =
                    (void *(*)(uint32_t))r_plf_funcs_p[188 / 4];
                void *data = get_data(acl_load16(msg + 4));
                length = acl_load16(msg + 2);
                ((void (*)(uint32_t, void *, uint32_t))(uintptr_t)callback)(
                    0, data, length);
            }

            if (status == 0)
                return 0;
        }
    }

    if (acl_load16(msg + 2) != 0) {
        void (*release)(uint32_t) =
            (void (*)(uint32_t))r_ip_funcs_p[204 / 4];
        release(acl_load16(msg + 4));
    }

complete:
    ((void (*)(uint32_t, uint32_t))r_ip_funcs_p[1596 / 4])(link, 1);
    return 0;
}
