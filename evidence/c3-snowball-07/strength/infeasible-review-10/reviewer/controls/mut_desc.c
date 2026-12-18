/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Reviewer mutation control: rewrite a descriptor's type byte through an indexed pointer. */
struct desc { void *a; void *b; unsigned char type; unsigned char p[3]; unsigned short c, d; unsigned short e; unsigned short f; };
extern struct desc g_eb_list_desc[11];
void mut_desc(unsigned k, unsigned char t) { g_eb_list_desc[k].type = t; }
void mut_desc_fixed(void) { g_eb_list_desc[5].type = 2; }
