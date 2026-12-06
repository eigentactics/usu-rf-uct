/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Host reference for fp_vectors.py: the result and the IEEE exception flags of one binary32
 * operation, taken from the host FPU (x86-64 SSE, FMA through libm) in a given rounding mode.
 * It knows nothing about xtemu.  Build: gcc -O1 -ffp-contract=off -frounding-math -fno-math-errno.
 *
 * stdin:  records of five little-endian words: op, a, b, c, rounding mode (0 nearest-even, 1 toward
 *         zero, 2 up, 3 down: the FCR.RoundMode encoding)
 * stdout: two words per record: result (binary32 bits, or 0/1 for a comparison), flags
 *         (bit 0 inexact, 1 underflow, 2 overflow, 3 divide by zero, 4 invalid: FSR order)
 * NaN results carry the host's payload rules, not the S3's; fp_vectors.py only uses their NaN-ness. */
#include <fenv.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>

enum { OP_ADD, OP_SUB, OP_MUL, OP_MADD, OP_MSUB, OP_DIV, OP_SQRT, OP_FLOAT, OP_UFLOAT,
       OP_OEQ, OP_OLT, OP_OLE, OP_UN, OP_UEQ, OP_ULT, OP_ULE };

typedef union { float f; uint32_t u; } fu;

int main(void) {
    static const int mode[4] = {FE_TONEAREST, FE_TOWARDZERO, FE_UPWARD, FE_DOWNWARD};
    uint32_t rec[5], out[2];
    while (fread(rec, 4, 5, stdin) == 5) {
        fu x, y, z, result;
        volatile float a, b, c, r = 0.0f;
        volatile int32_t si = (int32_t)rec[1];
        volatile uint32_t ui = rec[1];
        volatile int truth = -1;
        x.u = rec[1]; y.u = rec[2]; z.u = rec[3];
        a = x.f; b = y.f; c = z.f;
        fesetround(mode[rec[4] & 3]);
        feclearexcept(FE_ALL_EXCEPT);
        switch (rec[0]) {
        case OP_ADD: r = a + b; break;
        case OP_SUB: r = a - b; break;
        case OP_MUL: r = a * b; break;
        case OP_MADD: r = __builtin_fmaf(a, b, c); break;        /* c + a * b, one rounding */
        case OP_MSUB: r = __builtin_fmaf(-a, b, c); break;       /* c - a * b, one rounding */
        case OP_DIV: r = a / b; break;
        case OP_SQRT: r = __builtin_sqrtf(a); break;
        case OP_FLOAT: r = (float)si; break;                     /* b = scale, applied below (exact) */
        case OP_UFLOAT: r = (float)ui; break;
        case OP_OEQ: truth = a == b; break;                      /* quiet */
        case OP_OLT: truth = a < b; break;                       /* signaling: invalid for any NaN */
        case OP_OLE: truth = a <= b; break;
        case OP_UN: truth = __builtin_isunordered(a, b); break;
        case OP_UEQ: truth = !__builtin_islessgreater(a, b); break;
        case OP_ULT: truth = !__builtin_isgreaterequal(a, b); break;
        case OP_ULE: truth = !__builtin_isgreater(a, b); break;
        default: return 2;
        }
        int e = fetestexcept(FE_ALL_EXCEPT);
        if (rec[0] == OP_FLOAT || rec[0] == OP_UFLOAT) r = ldexpf(r, -(int)rec[2]);   /* a power of two: exact, no flags */
        result.f = r;
        out[0] = truth >= 0 ? (uint32_t)truth : result.u;
        out[1] = (e & FE_INEXACT ? 1u : 0) | (e & FE_UNDERFLOW ? 2u : 0) | (e & FE_OVERFLOW ? 4u : 0) | (e & FE_DIVBYZERO ? 8u : 0) | (e & FE_INVALID ? 16u : 0);
        fwrite(out, 4, 2, stdout);
    }
    return 0;
}
