/* SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0 */
/* Reviewer-40 control: an anchor-only, computed-address store of 0 to slot +332 of the OSI table.
   g_osi_funcs_p is defined here (static neighbours in the same section) so GCC addresses it through
   a section anchor; the store carries no relocation and no literal 332. */
typedef void (*fn_t)(unsigned, const char *, const char *, ...);
static int neighbour_a = 1;
static int neighbour_b = 2;
void *g_osi_funcs_p = (void *)0;   /* same .sdata/.data section as the neighbours */
int touch(void) { return neighbour_a + neighbour_b; }
void ctl_anchor_store(void)
{
    char *base = (char *)g_osi_funcs_p;
    __asm__("" : "+r"(base));
    base += 300;
    __asm__("" : "+r"(base));
    *(fn_t *)(base + 32) = (fn_t)0;          /* slot +332 */
}
