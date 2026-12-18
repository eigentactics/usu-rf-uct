/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com> */
/* SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Reviewer mutation control: four hidden ways to write g_pm+468. */
#include <string.h>
extern unsigned char g_pm[584] __attribute__((aligned(8)));
extern void (*fp)(void *);
__attribute__((noinline)) void mut_callee(unsigned char *p, int v) { p[8] = (unsigned char)v; }   /* p = g_pm+460 */
void mut_derived(int v) { unsigned char *q = g_pm + 400; if (v) q[68] = 1; }
void mut_arg(int v) { mut_callee(g_pm + 460, v); }
void mut_bulk(void) { memset(g_pm + 400, 1, 100); }
void mut_wide(unsigned v) { *(volatile unsigned *)(g_pm + 468) = v; *(volatile unsigned short *)(g_pm + 466) = 0; }
