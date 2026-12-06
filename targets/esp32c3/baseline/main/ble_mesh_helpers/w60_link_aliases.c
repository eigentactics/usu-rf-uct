/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Weak fallback string literals for Wave 60/61 ble_mesh (especially log_compressed). */
extern void w60_prb_cli_timeout_handler(void *);
__attribute__((weak)) void prb_cli_original_timeout_handler(void *a) { w60_prb_cli_timeout_handler(a); }
/* send_opcodes_aggregator_status.constprop.0 is globalized in agg_srv.c.o */
__attribute__((weak)) const char mbt_srv_cancel_blob_receive_impl[] = "";
