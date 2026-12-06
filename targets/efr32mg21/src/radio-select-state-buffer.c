/*
 * Reconstructed EFR32xG21 RAIL state buffer allocation.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

struct state_buffer {
    volatile uint32_t words[9];
    volatile uint8_t flags;
};

struct state_buffer_entry {
    struct state_buffer_entry *volatile next;
    uint32_t reserved;
    struct state_buffer *volatile buffer;
};

extern struct state_buffer_entry *volatile sl_rail_state_buffer_head;
extern uint32_t CORE_EnterCritical(void);
extern void CORE_ExitCritical(uint32_t state);

struct state_buffer *sli_rail_0ca222f7a680788c307a2bad1be33ff3(const volatile uint32_t *state)
{
    const uint32_t critical = CORE_EnterCritical();
    struct state_buffer *buffer = 0;
    for (struct state_buffer_entry *entry = sl_rail_state_buffer_head; entry; entry = entry->next) {
        buffer = entry->buffer;
        if (buffer && !(buffer->flags & 1)) {
            for (unsigned i = 0; i < 8; i += 4) {
                const uint32_t first = state[i];
                const uint32_t second = state[i + 1];
                const uint32_t third = state[i + 2];
                const uint32_t fourth = state[i + 3];
                buffer->words[i] = first;
                buffer->words[i + 1] = second;
                buffer->words[i + 2] = third;
                buffer->words[i + 3] = fourth;
            }
            buffer->words[8] = state[8];
            buffer->flags |= 1;
            break;
        }
    }
    CORE_ExitCritical(critical);
    return buffer;
}
