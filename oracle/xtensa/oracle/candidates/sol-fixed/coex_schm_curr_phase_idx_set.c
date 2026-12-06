/* Coordinator fix (Claude) of the Sol worker submission ports/esp32s3/oracle/candidates/sol/pilot-01a/coex_schm_curr_phase_idx_set.c: only the access widths of coex_schm_env changed (round 12 observes RAM access width): its declaration gains __attribute__((aligned(4))), its real alignment; otherwise byte-for-byte the worker's code. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

int coex_schm_curr_phase_idx_set(int index)
{
    if (coex_schm_lock() != 0) {
        return -1;
    }

    int result = -1;
    uintptr_t scheme_address =
        *(const volatile uint32_t *)(const volatile void *)(coex_schm_env + 0);

    if (scheme_address != 0) {
        uint16_t mode =
            *(const volatile uint16_t *)(const volatile void *)(coex_schm_env + 6);
        int phase_count = *(const volatile uint8_t *)scheme_address;

        if (mode == 64 && index == phase_count) {
            index = 0;
        }

        if (index < phase_count) {
            *(volatile uint8_t *)(coex_schm_env + 4) = (uint8_t)index;
            result = 0;
        }
    }

    typedef void (*phase_callback_t)(int);
    phase_callback_t callback =
        *(phase_callback_t const volatile *)(const volatile void *)(coex_schm_env + 20);

    (void)coex_schm_unlock();

    if (result == 0 && callback != 0) {
        callback(result);
    }
    return result;
}
