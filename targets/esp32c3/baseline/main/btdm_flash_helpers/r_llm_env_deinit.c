/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Build with GNU-compatible C for RV32 ILP32.
 *
 * llm.o's .LANCHOR0 (the pointer slot freed last) is that member's global
 * p_le_scan_duplicate_option.
 *
 * Keep the original storage and callees, but make this the sole definition
 * of r_llm_env_deinit. If llm_hci_env_deinit is local in the original object,
 * make that callee link-visible as well.
 */

typedef void (*osi_free_fn)(void *);
typedef void *env_word __attribute__((__may_alias__));
typedef osi_free_fn osi_free_word __attribute__((__may_alias__));

_Static_assert(sizeof(void *) == 4 && sizeof(osi_free_fn) == 4,
               "This implementation requires RV32 ILP32");

extern env_word volatile p_llm_env;
extern const unsigned char *volatile r_osi_funcs_p;
extern env_word volatile p_le_scan_duplicate_option;

extern const unsigned char *r_sdk_config_get_opts_ext(void);
extern void r_llm_env_adv_dup_filt_deinit_eco(void);

static int dup_filter_enabled(void)
{
    const volatile unsigned char *opts = r_sdk_config_get_opts_ext();
    return opts[35] != 0;
}

static env_word volatile *env_slot_at_8(void *env)
{
    return (env_word volatile *)((unsigned char *)env + 8);
}

static osi_free_fn osi_free_at_124(const unsigned char *table)
{
    return *(const osi_free_word volatile *)(table + 124);
}

static void llm_env_deinit_body(void) __asm__("llm_env_deinit_body");

static void __attribute__((used, noinline)) llm_env_deinit_body(void)
{
    if (p_llm_env != 0) {
        if (dup_filter_enabled())
            r_llm_env_adv_dup_filt_deinit_eco();

        void *child = *env_slot_at_8(p_llm_env);
        if (child != 0) {
            osi_free_at_124(r_osi_funcs_p)(child);
            *env_slot_at_8(p_llm_env) = 0;
        }

        const unsigned char *table = r_osi_funcs_p;
        void *env = p_llm_env;
        osi_free_at_124(table)(env);
        p_llm_env = 0;
    }

    if (dup_filter_enabled()) {
        void *saved = p_le_scan_duplicate_option;
        if (saved != 0) {
            osi_free_at_124(r_osi_funcs_p)(saved);
            p_le_scan_duplicate_option = 0;
        }
    }
}

/* Tail-call the final callee without guessing its C return type. */
__asm__(
    ".pushsection .text.r_llm_env_deinit,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl r_llm_env_deinit\n"
    ".type r_llm_env_deinit,@function\n"
    "r_llm_env_deinit:\n"
    "  addi sp,sp,-16\n"
    "  sw ra,12(sp)\n"
    "  call llm_env_deinit_body\n"
    "  lw ra,12(sp)\n"
    "  addi sp,sp,16\n"
    "  tail llm_hci_env_deinit\n"
    ".size r_llm_env_deinit,.-r_llm_env_deinit\n"
    ".popsection\n"
);
