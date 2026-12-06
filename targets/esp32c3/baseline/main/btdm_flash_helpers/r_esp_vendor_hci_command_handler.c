/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef uintptr_t (*esp_vendor_hci_callback_t)(
    uintptr_t opcode, uintptr_t arg1, uintptr_t arg2, uintptr_t arg3);

typedef struct {
    uint16_t opcode;
    esp_vendor_hci_callback_t callback;
} esp_vendor_hci_entry_t;

typedef struct {
    const esp_vendor_hci_entry_t *entries;
    uint16_t count;
} esp_vendor_hci_registry_t;

extern esp_vendor_hci_registry_t esp_handler;

_Static_assert(sizeof(uintptr_t) == 4, "requires RV32 ILP32");
_Static_assert(offsetof(esp_vendor_hci_entry_t, callback) == 4,
               "unexpected callback offset");
_Static_assert(sizeof(esp_vendor_hci_entry_t) == 8,
               "unexpected entry stride");
_Static_assert(offsetof(esp_vendor_hci_registry_t, count) == 4,
               "unexpected count offset");

uintptr_t r_esp_vendor_hci_command_handler(
    uintptr_t unused, uintptr_t arg1, uintptr_t arg2, uintptr_t opcode)
{
    (void)unused;

    const esp_vendor_hci_entry_t *entries = esp_handler.entries;
    if (entries == NULL)
        return 0;

    const unsigned int count = esp_handler.count;
    for (unsigned int i = 0; i < count; ++i) {
        if (entries[i].opcode == opcode) {
            esp_vendor_hci_callback_t callback = entries[i].callback;
            if (callback == NULL)
                return 0;
            return callback(opcode, arg1, arg2, opcode);
        }
    }

    return 0;
}
