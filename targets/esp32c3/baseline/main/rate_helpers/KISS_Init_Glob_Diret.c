/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void *pAkDiret;
extern void *SC_TAG;
extern void **g_osi_funcs_p;
extern uint32_t sc_smartconfig_restart(uint32_t);

typedef void *(*calloc_fn)(size_t, size_t);
typedef uint32_t (*timestamp_fn)(void);

enum {
    OSI_LOG_WRITE = 332 / 4,
    OSI_LOG_TIMESTAMP = 340 / 4,
    OSI_CALLOC = 368 / 4
};

static uint32_t init_diret_impl(uint32_t a0)
    __asm__("kiss_init_diret_impl") __attribute__((used, noinline));

extern uint32_t log_and_read_a0(int level, const void *tag, const char *fmt,
                               uint32_t timestamp, const void *fmt_tag,
                               void *logger)
    __asm__("kiss_init_diret_log");

/*
 * The entry shim passes through the incoming a0. The log shim leaves the
 * logger's outgoing a0 intact, even if the logger is declared void.
 */
__asm__(
    ".pushsection .text.KISS_Init_Glob_Diret,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl KISS_Init_Glob_Diret\n"
    ".type KISS_Init_Glob_Diret,@function\n"
    "KISS_Init_Glob_Diret:\n"
    "tail kiss_init_diret_impl\n"
    ".size KISS_Init_Glob_Diret, .-KISS_Init_Glob_Diret\n"
    ".type kiss_init_diret_log,@function\n"
    "kiss_init_diret_log:\n"
    "jr a5\n"
    ".size kiss_init_diret_log, .-kiss_init_diret_log\n"
    ".popsection\n"
);

uint32_t KISS_Init_Glob_Diret(void);

static uint32_t init_diret_impl(uint32_t a0)
{
    void *head = pAkDiret;
    void **osi = g_osi_funcs_p;
    void *logger;

    if (head == NULL) {
        head = ((calloc_fn)osi[OSI_CALLOC])(216, 1);
        pAkDiret = head;
        a0 = (uint32_t)(uintptr_t)head;
    } else {
        if (osi == NULL || (logger = osi[OSI_LOG_WRITE]) == NULL)
            return a0;

        const void *tag = SC_TAG;
        uint32_t timestamp = ((timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
        a0 = log_and_read_a0(1, tag, "E (%d) %s: pkiss head not null\n",
                             timestamp, SC_TAG, logger);
    }

    if (pAkDiret != NULL)
        return a0;

    osi = g_osi_funcs_p;
    if (osi != NULL && (logger = osi[OSI_LOG_WRITE]) != NULL) {
        const void *tag = SC_TAG;
        uint32_t timestamp = ((timestamp_fn)osi[OSI_LOG_TIMESTAMP])();
        (void)log_and_read_a0(1, tag, "E (%d) %s: init p_listen malloc err\n",
                              timestamp, SC_TAG, logger);
    }

    return sc_smartconfig_restart(0);
}
