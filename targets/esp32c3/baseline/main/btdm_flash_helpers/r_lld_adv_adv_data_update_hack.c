/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * RV32 ILP32 ABI declarations. The word-returning declarations capture
 * the value left in a0, including for callees that may be declared void
 * in the SDK. Compile this TU without cross-TU LTO type merging.
 *
 * .LANCHOR2 and .LC0 must resolve to the original lld_adv.o data.
 * If they are object-local or stripped, expose aliases at their original
 * section offsets and override the symbol names below. Do not allocate
 * a replacement flag array: the original array is shared controller state.
 */
#ifndef LLD_ADV_FLAGS_SYMBOL
#define LLD_ADV_FLAGS_SYMBOL "w59_lld_adv_LANCHOR2"
#endif
#ifndef LLD_ADV_ASSERT_FILE_SYMBOL
#define LLD_ADV_ASSERT_FILE_SYMBOL "w59_lld_adv_LC0"
#endif

typedef uint32_t word;
typedef uint16_t halfword __attribute__((__may_alias__));
typedef uintptr_t address_word __attribute__((__may_alias__));
typedef void (*osi_enter_fn)(word, word, word) __attribute__((__may_alias__));
typedef word (*osi_leave_fn)(word) __attribute__((__may_alias__));

_Static_assert(sizeof(uintptr_t) == 4 &&
               sizeof(osi_enter_fn) == 4 &&
               sizeof(osi_leave_fn) == 4, "requires RV32 ILP32");

extern volatile address_word r_osi_funcs_p;
extern volatile address_word lld_adv_env[];
extern volatile unsigned char adv_flags[] __asm__(LLD_ADV_FLAGS_SYMBOL);
extern const char assert_file[] __asm__(LLD_ADV_ASSERT_FILE_SYMBOL);

extern void r_ble_log_internal_x2(word, word, word);
extern word r_lld_adv_adv_data_set_hack(word, word, word, word, word);
extern word r_ble_util_buf_adv_tx_free(word);
extern word ke_msg_is_in_queue(word);
extern word r_assert_param(word, word, const char *, word);

word r_lld_adv_adv_data_update_hack(word index, word length, word buffer)
{
    volatile address_word *slot = &lld_adv_env[index];
    uintptr_t osi = r_osi_funcs_p;
    osi_enter_fn enter = *(const volatile osi_enter_fn *)(osi + 20);
    enter(index, length, buffer);

    uintptr_t env = *slot;
    word a0;

    if (env == 0) {
        a0 = ke_msg_is_in_queue(519);
        if (a0 == 0)
            a0 = r_assert_param(index, 0, assert_file, 0xE3E);
    } else {
        word state = *(const volatile unsigned char *)(env + 137);
        r_ble_log_internal_x2(0x40C000EFu,
                              (state << 24) | (index << 16) | buffer,
                              length);

        env = *slot;
        if (*(const volatile unsigned char *)(env + 137) == 0) {
            a0 = r_lld_adv_adv_data_set_hack(index, length, buffer, 1, 0);
        } else {
            a0 = *(const volatile halfword *)(env + 36);
            if (a0 != 0)
                a0 = r_ble_util_buf_adv_tx_free(a0);

            env = *slot;
            *(volatile halfword *)(env + 40) = (halfword)length;
            *(volatile halfword *)(env + 36) = (halfword)buffer;
            if (length == 0)
                adv_flags[index] = 1;
        }
    }

    osi = r_osi_funcs_p;
    osi_leave_fn leave = *(const volatile osi_leave_fn *)(osi + 24);
    return leave(a0);
}
