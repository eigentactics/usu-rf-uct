/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/osi_funcs.h"
#include "pp/pp.h"

typedef void (*pp_promis_rx_cb_t)(void *payload, void *header);

/* The message is two words: a header pointer and a payload pointer, both
   heap allocations that are released here. */
__attribute__((__section__(".wifirxiram.5")))
void ppProcessRxPktHdr(void **msg)
{
    pp_promis_rx_cb_t hook = (pp_promis_rx_cb_t)(uintptr_t)pTxRx->promis_rx_cb;

    if (hook != NULL)
        hook(msg[1], msg[0]);

    g_osi_funcs_p->_free(msg[1]);
    g_osi_funcs_p->_free(msg);
}
