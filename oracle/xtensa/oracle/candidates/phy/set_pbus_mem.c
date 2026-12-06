/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_pbus.o .text.set_pbus_mem (jump table .rodata.set_pbus_mem resolved from the
 * retail object's relocations). */
#include <stdint.h>
#include <string.h>

extern uint8_t rodata[];               /* retail static storage: .rodata of phy_pbus.o (88 bytes) */
extern uint8_t rodata_set_pbus_mem[];  /* retail jump table of the body (40 bytes) */
extern void save_pbus_reg(void);

#define REG(addr) (*(volatile uint32_t *)(addr))
#define PBUS_WDATA REG(0x600060cc)
#define PBUS_CTRL  REG(0x600060c8)
#define RO_WORD(off) (((const uint32_t *)(rodata + (off)))[0])

/* Program one range register (16-bit field at `shift`) with [start, start + n - 1] and write
 * the n table words into pbus memory starting at index start + 0x200.  Returns start + n. */
static uint32_t pbus_block(uint32_t reg_addr, uint32_t shift, const uint32_t *tbl, uint32_t n,
                           uint32_t start)
{
    uint32_t end = n + start;
    uint32_t field = (((end - 1) << 8) | start) & 0xffff;
    uint32_t v = REG(reg_addr);
    uint32_t idx = start + 0x200;
    uint32_t j;

    REG(reg_addr) = (field << shift) | (~(0xffffu << shift) & v);
    for (j = 0; j < n; j++) {
        PBUS_WDATA = tbl[j];
        PBUS_CTRL = ((idx & 0x3ff) << 8) | (PBUS_CTRL & 0xfffc00ff);
        PBUS_CTRL = PBUS_CTRL & 0xfffcffff;
        idx++;
    }
    return end;
}

void set_pbus_mem(void)
{
    uint32_t c[8], h[8];
    uint32_t a[4], b[3], b2[3], d[3], e[2], f[4], g[3], i3[3], jt[3], k[2];
    uint32_t n;
    uint32_t pos;

    a[0] = RO_WORD(0x08);
    a[1] = RO_WORD(0x0c);
    a[2] = RO_WORD(0x10);
    a[3] = RO_WORD(0x14);
    b[0] = RO_WORD(0x18);
    b[1] = RO_WORD(0x1c);
    b[2] = RO_WORD(0x20);
    memcpy(c, rodata + 0x24, 32);
    b2[0] = b[0];
    b2[1] = b[1];
    b2[2] = b[2];
    d[0] = RO_WORD(0x44);
    d[1] = RO_WORD(0x48);
    d[2] = RO_WORD(0x4c);
    e[0] = RO_WORD(0x50);
    e[1] = RO_WORD(0x54);
    f[0] = a[0];
    f[1] = 0x001717ff;
    f[2] = a[2];
    f[3] = a[3];
    g[0] = 0x000401ff;
    g[1] = 0x001801ff;
    g[2] = 0x001401ff;
    for (n = 0; n < 8; n++)
        h[n] = c[n];
    h[3] = 0x004831ff;
    i3[0] = 0x000401ff;
    i3[1] = 0x001801ff;
    i3[2] = 0x001401ff;
    jt[0] = 0x0014fdff;
    jt[1] = 0x0044ffff;
    jt[2] = 0x00f30000;
    k[0] = 0x004401ff;
    k[1] = 0x005401ff;

    pos = 0;
    pos = pbus_block(0x600060e0, 0, a, 4, pos);
    pos = pbus_block(0x600060e0, 16, b, 3, pos);
    pos = pbus_block(0x600060e4, 0, c, 8, pos);
    pos = pbus_block(0x600060e4, 16, b2, 3, pos);
    pos = pbus_block(0x600060e8, 0, d, 3, pos);
    pos = pbus_block(0x600060e8, 16, e, 2, pos);
    pos = pbus_block(0x600060ec, 0, f, 4, pos);
    pos = pbus_block(0x600060ec, 16, g, 3, pos);
    pos = pbus_block(0x600060f0, 0, h, 8, pos);
    pos = pbus_block(0x600060f0, 16, i3, 3, pos);
    pos = pbus_block(0x600060f4, 0, jt, 3, pos);
    pbus_block(0x600060f4, 16, k, 2, pos);
    save_pbus_reg();
}
