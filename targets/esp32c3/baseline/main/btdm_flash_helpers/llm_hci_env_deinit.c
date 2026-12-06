/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * This declaration must resolve to the original .LANCHOR1 storage.
 * If .LANCHOR1 is local to llm_hci.o, expose it under this name
 * before linking this translation unit as a replacement.
 */
extern volatile uint32_t llm_hci_env_anchor1 __asm__("w59_llm_hci_LANCHOR1");

void llm_hci_env_deinit(void)
{
    llm_hci_env_anchor1 = 0;
}
