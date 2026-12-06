/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>

extern const unsigned char *r_sdk_config_get_opts_ext(void);

/*
 * These labels must resolve to the original rf_txpwr.o data: a writable
 * 12-byte destination and two 12-byte source tables. The disassembly does
 * not include their definitions. If the anchors are assembler-local,
 * expose them as link-visible symbols when linking this replacement.
 */
extern unsigned char rtp_desc[12] __asm__("w59_rf_txpwr_LANCHOR0");
extern const unsigned char rtp_src_opt1[12] __asm__("w59_rf_txpwr_LANCHOR3");
extern const unsigned char rtp_src_default[12] __asm__("w59_rf_txpwr_LANCHOR4");

/* Use a distinct C identifier so the compiler emits the external call. */
extern void *rtp_copy(void *, const void *, size_t) __asm__("memcpy");

void *rtp_pwr_tbl_desc_init(void)
{
    const unsigned char *opts = r_sdk_config_get_opts_ext();
    const unsigned char *src =
        opts[14] == 1 ? rtp_src_opt1 : rtp_src_default;

    return rtp_copy(rtp_desc, src, 12);
}
