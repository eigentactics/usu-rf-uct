// SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
// SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
/* Reviewer control: planted callers of ppEnqueueTxDone / lmacTxDone with a possibly-NULL eb. */
struct esf_buf { char pad[44]; unsigned *desc; };
struct txq { struct esf_buf *head; };
extern void ppEnqueueTxDone(struct esf_buf *);
extern void lmacTxDone(struct esf_buf *, int);
extern struct esf_buf *esf_buf_alloc(void *, int, int);
/* P1: head of a queue that can be empty, dereferenced first (passes the author's deref-first test). */
void planted_head(struct txq *q) { struct esf_buf *eb = q->head; __asm__ volatile("lw t0,44(%0)"::"r"(eb):"t0"); ppEnqueueTxDone(eb); }
/* P2: allocation result passed unchecked to lmacTxDone (one level up). */
void planted_alloc(void) { lmacTxDone(esf_buf_alloc(0, 1, 0), 0); }
/* P3 (negative of the control): checked head -> should classify as non-NULL. */
void planted_checked(struct txq *q) { struct esf_buf *eb = q->head; if (eb) ppEnqueueTxDone(eb); }
