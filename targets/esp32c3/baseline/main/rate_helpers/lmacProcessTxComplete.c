/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/lmac.h"

extern uint32_t hal_mac_get_txq_state(uint32_t);
extern uint32_t hal_mac_get_txq_pmd(uint32_t, uint32_t *);
/* The RV32 call sites pass both a state selector and a queue mask. */
extern void hal_mac_clr_txq_state(uint32_t, uint32_t);

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_assert(int, const char *, const char *, uint32_t);
extern void wifi_gpio_debug(uint32_t, uint32_t);

extern void lmacProcessTxSuccess(uint8_t, uint32_t);
extern void lmacProcessTxRtsError(uint32_t, uint8_t, uint32_t);
extern void lmacProcessCtsTimeout(uint8_t, uint32_t);
extern void lmacProcessTxError(uint8_t, uint32_t, uint32_t);
extern void lmacProcessAckTimeout(uint8_t, uint32_t);

void lmacProcessTxComplete(void)
{
    uint32_t pending = hal_mac_get_txq_state(2);
    uint32_t pmd = 0;

    while (pending != 0) {
        unsigned queue = (unsigned)__builtin_ctz(pending);
        uint32_t mask = UINT32_C(1) << queue;
        size_t offset = (size_t)queue * sizeof(struct lmac_ac) +
                        offsetof(struct lmac_ac, state);

        pending &= ~mask;

        if (queue >= LMAC_AC_NUM ||
            our_instances_ptr[offset] != LMAC_AC_STATE_TRANSMITTING) {
            hal_mac_clr_txq_state(2, mask);
            wifi_log(6, 64, 3, "int: state=%d i=%d", (unsigned)our_instances_ptr[offset], queue);
            continue;
        }

        (void)hal_mac_get_txq_pmd(queue, &pmd);
        hal_mac_clr_txq_state(2, mask);
        wifi_gpio_debug(10, 2u + ((pmd & UINT32_C(0xf000)) != 0));

        switch ((pmd >> 12) & 15u) {
        case 0:
            lmacProcessTxSuccess((uint8_t)queue, (uint8_t)(pmd >> 16));
            break;
        case 1:
            lmacProcessTxRtsError((uint8_t)pmd, (uint8_t)queue, 0);
            break;
        case 2:
            lmacProcessCtsTimeout((uint8_t)queue, 0);
            break;
        case 4:
            lmacProcessTxError((uint8_t)queue, (uint8_t)pmd, 0);
            break;
        case 5:
            lmacProcessAckTimeout((uint8_t)queue, 0);
            break;
        default:
            wifi_assert(0, "lmac.c", "lmacProcessTxComplete", 1575);
            break;
        }
    }
}
