#!/usr/bin/env python3
"""Tests of the PC-1500 Saver/Loader (asm/uart1500_sl.asm, Basic/sl1500_pc1500.txt) without a PC-1500.

A small LH5801 simulator (only the instructions the SL uses, with the cycle counts of the pc1500emu opcode table: 1.3 MHz) runs
the routines with a memory laid out like the BASIC of the PC-1500 (pointers &7864..&7868), records the PC7 output with the cycle
count of every edge (decoded as 8N1 at 4800 bps) and feeds PB2 / PB0 with a bit stream. Tests: SAVE of programs of different
lengths, LOAD (also with +-3 % baud error, gaps, a glitch, PB0), checksum error, nothing received, does not fit, exact fit.
The installer text Basic/sl1500_pc1500.txt is parsed too: its DATA must give exactly the assembled code (and the patched PB0 bytes).
The routines of the system ROM that the SL calls (VEJ (CC), VEJ (CA), VMJ (A6), DEL_DIM_VAR_1) are run as machine code: their bytes are in ROM_FRAGMENTS
(identical in A01, A03 and A04; they are compared with the ROM listings PC-1500-A0x.asm when the directory is given in the environment variable PC1500_ROM_DIR)."""
import os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lh5801asm as A

CLK = 1.3e6
SRC = os.path.join(ROOT, 'asm', 'uart1500_sl.asm')


# bytes of the ROM routines the SL uses (C000-FFFF; the same in A01, A03, A04) and the vectors that reach them
ROM_FRAGMENTS = {
    0xC001: 'fd2a65fda82a68788461042e9a',                       # SA_XREG_2RAM  VEJ (CA): (78dd) := X
    0xD091: 'a57864ae7899e9789a009a' + 'cc67fb04a1789a84a1789993189a',    # DEL_DIM_VAR, DEL_DIM_VAR_1 (D09C)
    0xDDC8: 'fd0a45fd880a487845fdc8050afd8a089a',               # LOAD_XREG    VEJ (CC): X := (78dd)
    0xE451: 'fdedf00b029a',                                     # CHK_BRK      VMJ (A6)
    0xFFA6: 'e451', 0xFFCA: 'c001', 0xFFCC: 'ddc8'}             # vectors VMJ (A6), VEJ (CA), VEJ (CC)


def rom_image():
    m = bytearray(65536)
    for a, h in ROM_FRAGMENTS.items(): m[a:a + len(h) // 2] = bytes.fromhex(h)
    return m


def check_rom_listings(d):
    """compare ROM_FRAGMENTS with the listings PC-1500-A01/A03/A04.asm in the directory d (a01/PC-1500-A01.asm ...)"""
    for rev in ('a01', 'a03', 'a04'):
        known = {}
        for ln in open(os.path.join(d, rev, 'PC-1500-%s.asm' % rev.upper())):
            mm = re.search(r';\s+([0-9A-F]{4})\s+((?:[0-9a-f]{2})+)(?:\s|$)', ln)
            if mm and not ln.lstrip().startswith(';'):
                a = int(mm.group(1), 16)
                for i in range(0, len(mm.group(2)), 2): known[a + i // 2] = int(mm.group(2)[i:i + 2], 16)
        ok = all(known.get(a + i // 2) == int(h[i:i + 2], 16) for a, h in ROM_FRAGMENTS.items() for i in range(0, len(h), 2))
        print('%-48s %s' % ('ROM fragments = listing PC-1500-%s.asm' % rev.upper(), 'ok' if ok else 'FAIL'))
        if not ok: FAILS.append('ROM listing ' + rev)


class Cpu:
    def __init__(self, mem, rx=(), rxmask=4):
        self.m = mem; self.a = 0; self.x = 0x1234; self.y = 0x5678; self.u = 0x9ABC; self.c = 0; self.z = 0; self.ie = 1
        self.s = 0x7BF0; self.p = 0; self.now = 0; self.tx = []; self.txl = 1; self.rx = list(rx); self.ri = 0; self.lvl = 1
        self.rxmask = rxmask; self.io = [0] * 16; self.io[8] = 0x80
        self.wranges = [(0x4000, 0x4800), (0x7600, 0x8000)]      # writable memory (a PC-1500A with CE-161: 0000-57FF)
        for a, h in ROM_FRAGMENTS.items(): self.m[a:a + len(h) // 2] = bytes.fromhex(h)
        self.brk_at = None; self.brk_done = False; self.polls = 0

    # --- memory (ME0: RAM 4000-47FF, 7600-7FFF; ME1: LH5811 ports F000-F00F)
    def rd(self, a): return self.m[a & 0xFFFF]
    def wr(self, a, v):
        a &= 0xFFFF
        for lo_, hi_ in self.wranges:
            if lo_ <= a < hi_: self.m[a] = v & 0xFF
    def rd1(self, a):
        a &= 15
        if a == 11 and self.brk_at is not None and not self.brk_done and self.now >= self.brk_at:
            self.io[11] |= 2; self.brk_done = True              # the BREAK key (flag of the LH5811)
        if a == 15:
            while self.ri < len(self.rx) and self.rx[self.ri][0] <= self.now: self.lvl = self.rx[self.ri][1]; self.ri += 1
            return self.rxmask if self.lvl else 0
        return self.io[a]
    def wr1(self, a, v):
        a &= 15; self.io[a] = v & 0xFF
        if a == 8:
            l = (v >> 7) & 1
            if l != self.txl: self.tx.append((self.now, l)); self.txl = l
    def push(self, v): self.wr(self.s, v); self.s -= 1
    def pop(self): self.s += 1; return self.rd(self.s)
    def fetch(self): v = self.rd(self.p); self.p = (self.p + 1) & 0xFFFF; return v
    def add(self, a, b, c):
        s = a + b + c; self.c = 1 if s > 255 else 0; self.z = 1 if (s & 255) == 0 else 0; return s & 255
    def step(self):
        o = self.fetch(); m = self.m
        X, Y, U = 'x', 'y', 'u'
        def reg(n): return getattr(self, n)
        def setr(n, v): setattr(self, n, v & 0xFFFF)
        def lo(n): return reg(n) & 255
        def hi(n): return reg(n) >> 8
        def setlo(n, v): setr(n, (reg(n) & 0xFF00) | (v & 255))
        def sethi(n, v): setr(n, (reg(n) & 0x00FF) | ((v & 255) << 8))
        def ld(v): self.a = v; self.z = 1 if v == 0 else 0
        def cmp(v): self.add(self.a, (~v) & 255, 1)
        def br(cond, fwd):
            i = self.fetch()
            if cond: self.p = (self.p + i if fwd else self.p - i) & 0xFFFF; return None
            return 8
        t = {0x04: lambda: (ld(lo(X)), 5)[1], 0x14: lambda: (ld(lo(Y)), 5)[1], 0x24: lambda: (ld(lo(U)), 5)[1],
             0x84: lambda: (ld(hi(X)), 5)[1], 0x94: lambda: (ld(hi(Y)), 5)[1], 0xA4: lambda: (ld(hi(U)), 5)[1],
             0x05: lambda: (ld(self.rd(self.x)), 6)[1], 0x15: lambda: (ld(self.rd(self.y)), 6)[1],
             0x45: lambda: (ld(self.rd(self.x)), setattr(self, 'x', (self.x + 1) & 0xFFFF), 6)[2],
             0x08: lambda: (sethi(X, self.a), 5)[1], 0x0A: lambda: (setlo(X, self.a), 5)[1],
             0x18: lambda: (sethi(Y, self.a), 5)[1], 0x1A: lambda: (setlo(Y, self.a), 5)[1],
             0x28: lambda: (sethi(U, self.a), 5)[1], 0x2A: lambda: (setlo(U, self.a), 5)[1],
             0x0E: lambda: (self.wr(self.x, self.a), 6)[1], 0x1E: lambda: (self.wr(self.y, self.a), 6)[1],
             0x41: lambda: (self.wr(self.x, self.a), setattr(self, 'x', (self.x + 1) & 0xFFFF), 6)[2],
             0x06: lambda: (cmp(lo(X)), 6)[1], 0x16: lambda: (cmp(lo(Y)), 6)[1], 0x26: lambda: (cmp(lo(U)), 6)[1],
             0x86: lambda: (cmp(hi(X)), 6)[1], 0x96: lambda: (cmp(hi(Y)), 6)[1], 0xA6: lambda: (cmp(hi(U)), 6)[1],
             0xA2: lambda: (setattr(self, 'a', self.add(self.a, hi(U), self.c)), 6)[1],
             0x38: lambda: 5, 0xF9: lambda: (setattr(self, 'c', 0), 4)[1], 0xFB: lambda: (setattr(self, 'c', 1), 4)[1],
             0x44: lambda: (setr(X, self.x + 1), 5)[1], 0x54: lambda: (setr(Y, self.y + 1), 5)[1],
             0x46: lambda: (setr(X, self.x - 1), 5)[1], 0x56: lambda: (setr(Y, self.y - 1), 5)[1],
             0x62: lambda: (setlo(U, self.add(lo(U), 255, 0)), 5)[1], 0xDF: lambda: (setattr(self, 'a', self.add(self.a, 255, 0)), 5)[1],
             0x9A: lambda: (setattr(self, 'p', (lambda h, l: (h << 8) | l)(self.pop(), self.pop())), 11)[1]}
        if o in t: return t[o]()
        if o in (0x48, 0x4A, 0x58, 0x5A, 0x68, 0x6A):          # LDI
            i = self.fetch(); r = {0x4: X, 0x5: Y, 0x6: U}[o >> 4]
            (setlo if o & 2 else sethi)(r, i); return 6 if o & 2 else 5
        if o == 0xB5: ld(self.fetch()); return 6
        if o == 0xB7: cmp(self.fetch()); return 7                  # CPI A
        if o == 0xBF: self.z = 1 if (self.a & self.fetch()) == 0 else 0; return 7
        if o in (0xA5, 0xA7, 0xAE):
            ad = (self.fetch() << 8) | self.fetch()
            if o == 0xA5: ld(self.rd(ad)); return 12
            if o == 0xA7: cmp(self.rd(ad)); return 13
            self.wr(ad, self.a); return 12
        if o == 0x88:
            i = self.fetch(); old = lo(U); setlo(U, old - 1)
            if old != 0: self.p = (self.p - i) & 0xFFFF; return 11
            return 8
        if o == 0x89: return br(not self.z, 1) or 10
        if o == 0x8B: return br(self.z, 1) or 10
        if o == 0x81: return br(not self.c, 1) or 10
        if o == 0x83: return br(self.c, 1) or 10
        if o == 0x99: return br(not self.z, 0) or 11
        if o == 0x9B: return br(self.z, 0) or 11
        if o == 0x93: return br(self.c, 0) or 11
        if o == 0x8E: i = self.fetch(); self.p = (self.p + i) & 0xFFFF; return 8
        if o == 0x9E: i = self.fetch(); self.p = (self.p - i) & 0xFFFF; return 9
        if o == 0xD1:                                               # ROR
            b0 = self.a & 1; self.a = (self.a >> 1) | (0x80 if self.c else 0); self.c = b0; self.z = 1 if self.a == 0 else 0; return 8
        if o == 0xD5:                                               # SHR
            b0 = self.a & 1; self.a >>= 1; self.c = b0; self.z = 1 if self.a == 0 else 0; return 8
        if o == 0x65: ld(self.rd(self.u)); self.u = (self.u + 1) & 0xFFFF; return 6                  # LIN U
        if o == 0x61: self.wr(self.u, self.a); self.u = (self.u + 1) & 0xFFFF; return 6             # SIN U
        if o == 0x2E: self.wr(self.u, self.a); return 6                                              # STA (U)
        if o == 0x03: self.a = self.add(self.a, self.rd(self.x), self.c); return 7                   # ADC (X)
        if o == 0xD9:                                                                                # SHL
            b7 = self.a >> 7; self.a = (self.a << 1) & 255; self.c = b7; self.z = 1 if self.a == 0 else 0; return 8
        if o == 0x4B: i = self.fetch(); v = self.rd(self.x) | i; self.wr(self.x, v); self.z = 1 if v == 0 else 0; return 13   # ORI (X),imm
        if o == 0xE9:                                                                                # ANI (abs),imm
            ad = (self.fetch() << 8) | self.fetch(); i = self.fetch(); v = self.rd(ad) & i; self.wr(ad, v); self.z = 1 if v == 0 else 0; return 19
        if o == 0xA1:                                                                                # SBC (abs)
            ad = (self.fetch() << 8) | self.fetch(); self.a = self.add(self.a, (~self.rd(ad)) & 255, self.c); return 13
        if o == 0xBE:                                                                                # SJP
            ad = (self.fetch() << 8) | self.fetch(); self.push(self.p & 255); self.push(self.p >> 8); self.p = ad; return 19
        if o == 0xCD or (0xC0 <= o <= 0xF6 and o % 2 == 0 and o not in (0xD0,)):                     # VMJ nn / VEJ (n): a call through the ROM vectors
            if o == 0xCD: vec = 0xFF00 + self.rd(self.p); self.p = (self.p + 1) & 0xFFFF
            else: vec = 0xFF00 + o
            self.push(self.p & 255); self.push(self.p >> 8)
            self.p = (self.rd(vec) << 8) | self.rd(vec + 1); return 17
        if o == 0xFD:
            o2 = self.fetch()
            if o2 == 0x0A: self.x = (self.pop() << 8) | self.pop(); return 15                 # POP X
            if o2 == 0x88: self.push(self.x & 255); self.push(self.x >> 8); return 14           # PSH X
            if o2 == 0x2A: self.u = (self.pop() << 8) | self.pop(); return 15                 # POP U
            if o2 == 0xA8: self.push(self.u & 255); self.push(self.u >> 8); return 14           # PSH U
            if o2 == 0x18: self.x = self.y; return 11                                          # LDX Y
            if o2 in (0xE9, 0xED):                                                             # ANI / BII #(abs),imm (the ports, ME1)
                ad = (self.fetch() << 8) | self.fetch(); i = self.fetch(); assert 0xF000 <= ad < 0xF010
                v = self.rd1(ad) & i
                if o2 == 0xE9: self.wr1(ad, v); return 23
                self.z = 1 if v == 0 else 0; return 17
            if o2 == 0x59: i = self.fetch(); v = self.rd1(self.y) & i; self.wr1(self.y, v); self.z = 1 if v == 0 else 0; return 17
            if o2 == 0x5B: i = self.fetch(); v = self.rd1(self.y) | i; self.wr1(self.y, v); self.z = 1 if v == 0 else 0; return 17
            if o2 == 0x5D: i = self.fetch(); self.z = 1 if (self.rd1(self.y) & i) == 0 else 0; return 14
            if o2 == 0x62: sethi(U, self.add(hi(U), 255, 0)); return 9
            if o2 == 0x5A: self.y = self.x; return 11
            if o2 == 0xC8: self.push(self.a); return 11
            if o2 == 0x8A: self.a = self.pop(); self.z = 1 if self.a == 0 else 0; return 12
            if o2 == 0xBE: self.ie = 0; return 8
            if o2 == 0x81: self.ie = 1; return 8
            raise SystemExit('FD %02X not supported at %04X' % (o2, self.p - 2))
        raise SystemExit('opcode %02X not supported at %04X' % (o, self.p - 1))

    def run(self, entry, maxc=300_000_000):
        self.p = entry
        self.s = 0x7BF0
        self.push(0xF0); self.push(0x6F)            # return address 6FF0: the low byte is pushed first (as by the CPU)
        while self.p != 0x6FF0 and self.now < maxc:
            self.now += self.step()
        return self.now


import build_sl1500 as B


def assemble(consts=None, ce161=False):
    k = dict(consts or {})
    if ce161: k['LIMH'] = B.CE_LIMH
    code, lab, _ = A.assemble(B.source(ce161), k)
    return code, lab


def prog(n, seed=1):
    random.seed(seed); b = bytearray(); ln = 10
    while len(b) < n:
        L = random.randint(1, 30)
        b += bytes([ln >> 8, ln & 255, L]) + bytes(random.randint(1, 0xEF) for _ in range(L - 1)) + b'\r'; ln += 10
    return bytes(b)


def decode(tx, baud=4800):
    bt = CLK / baud; out = []; pos = 0; issues = 0
    def lvl(t):
        l = 1
        for c, v in tx:
            if c <= t: l = v
            else: break
        return l
    while True:
        st = [c for c, v in tx if v == 0 and c >= pos]
        if not st: break
        t0 = st[0]; bits = [lvl(t0 + bt * (k + .5)) for k in range(10)]
        if bits[0] != 0 or bits[9] != 1: issues += 1
        out.append(sum(bits[1 + k] << k for k in range(8))); pos = t0 + bt * 9.5
    return bytes(out), issues


def edges(data, baud=4800, err=0.0, t0=100000, gap=0.0):
    bt = CLK / baud * (1 + err); ev = []; t = t0
    for b in data:
        for bit in [0] + [(b >> k) & 1 for k in range(8)] + [1]:
            ev.append((int(t), bit)); t += bt
        t += gap * bt
    ev.append((int(t), 1)); out = []; l = 1
    for c, v in ev:
        if v != l: out.append((c, v)); l = v
    return out


def memory(start, content, end_ptr, ramh=0x48):
    m = bytearray(65536)
    m[start:start + len(content)] = content
    m[0x7864] = ramh; m[0x7865:0x7867] = start.to_bytes(2, 'big'); m[0x7867:0x7869] = end_ptr.to_bytes(2, 'big')
    m[0x7869:0x786B] = b'\x11\x11'                 # the "edit start": LOAD sets it to the start of the program, as NEW does
    m[0x7899] = ramh; m[0x789A] = 0                 # VAR_START: no dimensioned variables
    return m


FAILS = []


def check(name, ok, info=''):
    print('%-48s %s %s' % (name, 'ok' if ok else 'FAIL', info))
    if not ok: FAILS.append(name)


def ce161_tests():
    """CE-161 version: the code at &3E00 (LOAD) / &3F00 (SAVE); RAM &0000-&57FF; a program must never reach the code"""
    code, lab = assemble(ce161=True)
    LA, SA = B.CE_LOAD, B.CE_SAVE
    wr = [(0x0000, 0x5800), (0x7600, 0x8000)]

    def mem(start, content=b'\xff', end=None, ramh=0x58):
        m = memory(start, content, start if end is None else end, ramh)
        m[LA:LA + lab['SAVE']] = code[:lab['SAVE']]; m[SA:SA + len(code) - lab['SAVE']] = code[lab['SAVE']:]
        return m
    sl = lambda m: bytes(m[LA:LA + lab['SAVE']]) + bytes(m[SA:SA + len(code) - lab['SAVE']])
    for st in (0x00C5, 0x0100, 0x0300, 0x4000):
        p = prog(700, 3)
        m = mem(st, p + b'\xff', st + len(p)); c = Cpu(m); c.wranges = wr; c.run(SA)
        got, iss = decode(c.tx)
        check('CE-161 SAVE from &%04X' % st, got == p + bytes([sum(p) & 255]) and not iss and c.x == 1 and sl(m) == code[:lab['SAVE']] + code[lab['SAVE']:])
    def load(st, p, f=None):
        f = f if f is not None else p + bytes([sum(p) & 255])
        m = mem(st); c = Cpu(m, edges(f)); c.wranges = wr; c.run(LA)
        return c, m
    for st in (0x00C5, 0x0300, 0x4000):
        p = prog(500, 4)
        c, m = load(st, p)
        check('CE-161 LOAD to &%04X' % st, c.x == 1 and bytes(m[st:st + len(p)]) == p and m[st + len(p)] == 0xFF and sl(m) == code[:lab['SAVE']] + code[lab['SAVE']:], 'X=%d' % c.x)
    # a program that would reach the code of the SL: error 4, memory empty, the SL is not touched
    for st, n in ((0x3D00, 600), (0x3A00, 1700), (0x3C00, 600)):
        p = prog(n, 5)
        c, m = load(st, p)
        check('CE-161 LOAD would reach &3E00 (start &%04X, %d B) -> 4' % (st, len(p)), c.x == 4 and m[st] == 0xFF and m[0x7867:0x7869] == st.to_bytes(2, 'big') and sl(m) == code, 'X=%d' % c.x)
    # exact fit: the last byte (checksum) at &3DFF
    st = 0x3D00; p = bytearray(prog(300, 6)); p = bytes(p[:0xFF - 1] if len(p) > 0xFF - 1 else p)
    while len(p) < 0xFF - 1: p += b'\x01'
    # file = p + checksum = 0xFF bytes: &3D00..&3DFE ; one byte more: &3DFF
    p = p + b'\x01'
    c, m = load(st, p); check('CE-161 LOAD exact fit (last byte at &3DFF)', c.x == 1 and m[0x3DFF] == 0xFF and m[0x7867:0x7869] == (0x3DFF).to_bytes(2, 'big') and sl(m) == code, 'X=%d' % c.x)
    p = p + b'\x01'
    c, m = load(st, p); check('CE-161 LOAD one byte too long -> 4', c.x == 4 and m[st] == 0xFF and sl(m) == code, 'X=%d' % c.x)
    # the installer text
    txt = open(os.path.join(ROOT, 'archive', 'sl1500_ce161.txt')).read().splitlines()
    data = []
    for ln in txt:
        m_ = re.match(r'^(\d+) (.*)$', ln)
        if int(m_.group(1)) >= 1000 and m_.group(2).startswith('DATA '): data += [int(v) for v in m_.group(2)[5:].split(',')]
    check('CE-161 installer: DATA = assembled code + checksum', bytes(data[:-1]) == code and data[-1] == sum(code))
    check('CE-161 installer: every line <= 80 characters', max(len(l) for l in txt) <= 80, '(longest %d)' % max(len(l) for l in txt))
    print('CE-161 code %d bytes (LOAD %d + SAVE %d): LOAD &%04X, SAVE &%04X; the code ends at &%04X' % (len(code), lab['SAVE'], len(code) - lab['SAVE'], LA, SA, SA + len(code) - lab['SAVE'] - 1))


def ml_tests():
    """PC-1500A version: the code in the machine language RAM (LOAD &7C10, SAVE &7D00), the BASIC from &40C5 (after NEW0), RAM to &57FF"""
    code, lab = assemble()
    LA, SA = B.ML_LOAD, B.ML_SAVE
    wr = [(0x4000, 0x5800), (0x7600, 0x8000)]
    start = 0x40C5

    def mem(content=b'\xff', end=None, ramh=0x58):
        m = memory(start, content, start if end is None else end, ramh)
        m[LA:LA + lab['SAVE']] = code[:lab['SAVE']]; m[SA:SA + len(code) - lab['SAVE']] = code[lab['SAVE']:]
        return m
    sl = lambda m: bytes(m[LA:LA + lab['SAVE']]) + bytes(m[SA:SA + len(code) - lab['SAVE']])
    for n in (0, 60, 700, 3000):
        p = prog(n, 7) if n else b''
        m = mem(p + b'\xff', start + len(p)); c = Cpu(m); c.wranges = wr; c.run(SA)
        got, iss = decode(c.tx)
        check('PC-1500A (&7D00) SAVE %d bytes' % len(p), got == p + bytes([sum(p) & 255]) and not iss and c.x == 1 and c.c == 1 and c.ie == 1)
    for n in (0, 80, 900):
        p = prog(n, 8) if n else b''
        m = mem(); c = Cpu(m, edges(p + bytes([sum(p) & 255]))); c.wranges = wr; c.run(LA)
        check('PC-1500A (&7C10) LOAD %d bytes' % len(p), c.x == 1 and bytes(m[start:start + len(p)]) == p and m[start + len(p)] == 0xFF and m[0x7867:0x7869] == (start + len(p)).to_bytes(2, 'big') and sl(m) == code, 'X=%d' % c.x)
    p = prog(700, 9)
    m = mem(ramh=0x42); c = Cpu(m, edges(p + bytes([sum(p) & 255]))); c.wranges = wr; c.run(LA)
    check('PC-1500A LOAD too long -> 4, memory empty', c.x == 4 and m[start] == 0xFF and m[0x7867:0x7869] == start.to_bytes(2, 'big') and sl(m) == code, 'X=%d' % c.x)
    txt = open(os.path.join(ROOT, 'Basic', 'sl1500_pc1500a.txt')).read().splitlines()
    data = []
    for ln in txt:
        m_ = re.match(r'^(\d+) (.*)$', ln)
        if int(m_.group(1)) >= 1000 and m_.group(2).startswith('DATA '): data += [int(v) for v in m_.group(2)[5:].split(',')]
    check('PC-1500A installer: DATA = assembled code + checksum', bytes(data[:-1]) == code and data[-1] == sum(code))
    check('PC-1500A installer: every line <= 80 characters', max(len(l) for l in txt) <= 80, '(longest %d)' % max(len(l) for l in txt))
    pk = re.findall(r'POKE L\+(\d+),', '\n'.join(txt))
    c0, _ = assemble(); c1, _ = assemble({'DB': 0xFE, 'BM': 1})
    diff = [i for i in range(len(c0)) if c0[i] != c1[i]]
    check('PC-1500A installer: the PB0 patches are the bytes that differ', sorted(int(v) for v in pk) == diff, '(%s)' % diff)
    print('PC-1500A code %d bytes: LOAD &%04X-&%04X, SAVE &%04X-&%04X (&7C00 itself cannot be written)' % (len(code), LA, LA + lab['SAVE'] - 1, SA, SA + len(code) - lab['SAVE'] - 1))


def main():
    code, lab = assemble()
    LOADA, SAVEA = 0x4100, 0x4200
    start = 0x4300
    # ---------------- SAVE
    for n in (0, 5, 60, 300, 700):
        p = prog(n) if n else b''
        m = memory(start, p + b'\xff', start + len(p))
        m[LOADA:LOADA + lab['SAVE']] = code[:lab['SAVE']]; m[SAVEA:SAVEA + len(code) - lab['SAVE']] = code[lab['SAVE']:]
        c = Cpu(m); c.run(SAVEA)
        got, iss = decode(c.tx)
        exp = p + bytes([sum(p) & 255])
        ok = got == exp and not iss and c.x == 1 and c.c == 1 and c.ie == 1 and c.s == 0x7BF0 and m[start + len(p)] == 0xFF and m[0x7867:0x7869] == (start + len(p)).to_bytes(2, 'big') and bytes(m[start:start + len(p)]) == p and m[0x7865:0x7867] == start.to_bytes(2, 'big')
        check('SAVE %d bytes' % len(p), ok, '(%d cycles = %.2f bit times per byte)' % (c.now, c.now / max(1, len(exp)) / (CLK / 4800)))
    # ---------------- LOAD
    def load(p, f=None, ramh=0x48, consts=None, rxmask=4, edge_kw=None, extra=(), maxc=300_000_000):
        cd, lb = assemble(consts)
        f = f if f is not None else p + bytes([sum(p) & 255])
        m = memory(start, b'\xff', start, ramh); m[LOADA:LOADA + lb['SAVE']] = cd[:lb['SAVE']]
        c = Cpu(m, list(extra) + edges(f, **(edge_kw or {})), rxmask); c.run(LOADA, maxc)
        return c, m
    for n in (0, 1, 80, 300, 700):
        p = prog(n) if n else b''
        for kw in ({}, {'err': 0.03}, {'err': -0.03}, {'gap': 3.7}, {'t0': 123457}):
            c, m = load(p, edge_kw=kw)
            ok = c.x == 1 and bytes(m[start:start + len(p)]) == p and m[start + len(p)] == 0xFF and m[0x7867:0x7869] == (start + len(p)).to_bytes(2, 'big') and c.c == 1 and c.ie == 1 and c.s == 0x7BF0 and m[0x7869:0x786B] == start.to_bytes(2, 'big') and m[0x7899] == 0x48 and m[0x789A] == 0
            check('LOAD %d bytes %s' % (len(p), kw or ''), ok, 'X=%d' % c.x)
    p = prog(100)
    c, m = load(p, f=p + bytes([(sum(p) + 1) & 255])); check('LOAD checksum error -> 2, memory empty', c.x == 2 and m[start] == 0xFF and m[0x7867:0x7869] == start.to_bytes(2, 'big'), 'X=%d' % c.x)
    p = prog(1700)
    c, m = load(p); check('LOAD too long -> 4, memory empty', c.x == 4 and m[start] == 0xFF and m[0x7867:0x7869] == start.to_bytes(2, 'big'), 'X=%d' % c.x)
    p = bytearray(prog(1200))
    cap = 0x4800 - start
    while len(p) < cap - 1: p += b'\x01'
    p = bytes(p[:cap - 1])
    c, m = load(p); check('LOAD exact fit (to &47FF)', c.x == 1 and m[0x7867:0x7869] == (0x47FF).to_bytes(2, 'big') and m[0x47FF] == 0xFF, 'X=%d' % c.x)
    p = prog(30)
    c, m = load(p, extra=[(60000, 0), (60040, 1)]); check('LOAD glitch before the start bit', c.x == 1 and bytes(m[start:start + len(p)]) == p)
    p = prog(80)
    c, m = load(p, consts={'DB': 0xFE, 'BM': 1}, rxmask=1); check('LOAD with PB0', c.x == 1 and bytes(m[start:start + len(p)]) == p)
    for sign in (1, -1):
        last = 0
        for e in range(10, 100, 5):
            if not all(load(prog(200), edge_kw={'err': sign * e / 1000, 't0': t})[0].x == 1 for t in (100000, 100137, 100211)): break
            last = e
        check('LOAD baud error tolerance %+d%%' % sign, last >= 30, '(up to %+.1f %%)' % (sign * last / 10))
    c, m = load(b'', f=b''); check('LOAD nothing received -> 3 after about 30 s', c.x == 3 and 25 < c.now / CLK < 35, '(%.1f s)' % (c.now / CLK))
    # ---------------- ROM routines: BREAK, dimensioned variables, edit start
    p = prog(120)
    def load_brk(f, brk_at, stale=False, ramh=0x48):
        cd, lb = assemble()
        m = memory(start, b'\xff', start, ramh); m[LOADA:LOADA + lb['SAVE']] = cd[:lb['SAVE']]
        m[start:start + 5] = b'\x00\x0A\x02\x0D\xFF'; m[0x7867:0x7869] = (start + 4).to_bytes(2, 'big')       # an old program: 10 (empty)
        c = Cpu(m, edges(f) if f else [], 4); c.brk_at = brk_at
        if stale: c.io[11] = 2
        c.run(LOADA, 300_000_000)
        return c, m
    c, m = load_brk(b'', 5 * int(CLK))
    check('LOAD BREAK while waiting for the 1st byte -> 3, program untouched', c.x == 3 and 4.9 < c.now / CLK < 5.1 and m[start:start + 5] == b'\x00\x0A\x02\x0D\xFF' and m[0x7867:0x7869] == (start + 4).to_bytes(2, 'big') and c.c == 1 and c.ie == 1 and c.s == 0x7BF0 and not c.io[11] & 2, 'X=%d after %.2f s' % (c.x, c.now / CLK))
    f = p + bytes([sum(p) & 255])
    part = f[:60]; t_end = 100000 + 60 * 10 * CLK / 4800            # the sender stops after 60 bytes (the end of the file is the 0.5 s of silence)
    c, m = load_brk(part, int(t_end + 0.05 * CLK))
    check('LOAD BREAK in a pause of the file -> 2 at once, memory empty', c.x == 2 and m[start] == 0xFF and m[0x7867:0x7869] == start.to_bytes(2, 'big') and c.s == 0x7BF0 and not c.io[11] & 2 and c.now < t_end + 0.2 * CLK, 'X=%d, %.0f ms after the last byte' % (c.x, (c.now - t_end) / CLK * 1000))
    c, m = load_brk(part, 10 ** 12)
    check('LOAD a file that stops after 60 bytes (no BREAK) -> 2 after 0.5 s', c.x == 2 and m[start] == 0xFF and 0.45 < (c.now - t_end) / CLK < 0.6, 'X=%d, %.0f ms' % (c.x, (c.now - t_end) / CLK * 1000))
    c, m = load_brk(f, 10 ** 12, stale=True)
    check('LOAD: an old BREAK flag is cleared at the start', c.x == 1 and bytes(m[start:start + len(p)]) == p and c.s == 0x7BF0, 'X=%d' % c.x)
    c, m = load_brk(f, 3 * int(CLK))                # BREAK pressed after the file: nothing happens
    check('LOAD: BREAK after the file does no harm', c.x == 1 and bytes(m[start:start + len(p)]) == p, 'X=%d' % c.x)
    # dimensioned variables: VAR_START is moved to the end of the RAM when the program reaches them (as the ROM does after entering a line)
    def load_var(vs, p):
        cd, lb = assemble()
        m = memory(start, b'\xff', start, 0x48); m[LOADA:LOADA + lb['SAVE']] = cd[:lb['SAVE']]
        m[0x7899:0x789B] = vs.to_bytes(2, 'big')
        c = Cpu(m, edges(p + bytes([sum(p) & 255]))); c.run(LOADA)
        return c, m
    p = prog(300)
    c, m = load_var(start + 200, p)
    check('LOAD over dimensioned variables: they are deleted (VAR_START := RAM end)', c.x == 1 and bytes(m[start:start + len(p)]) == p and m[0x7899] == 0x48 and m[0x789A] == 0, 'X=%d VAR_START=%02X%02X' % (c.x, m[0x7899], m[0x789A]))
    c, m = load_var(0x4700, p)
    check('LOAD below dimensioned variables: they stay', c.x == 1 and m[0x7899] == 0x47 and m[0x789A] == 0)
    c, m = load_var(start + len(p), p)
    check('LOAD up to the dimensioned variables (checksum byte = VAR_START): they are deleted', c.x == 1 and m[0x7899] == 0x48, 'VAR_START=%02X%02X' % (m[0x7899], m[0x789A]))
    d = os.environ.get('PC1500_ROM_DIR')
    if d: check_rom_listings(d)
    # ---------------- installer
    txt = open(os.path.join(ROOT, 'Basic', 'sl1500_pc1500.txt')).read().splitlines()
    data = []
    for ln in txt:
        m_ = re.match(r'^(\d+) (.*)$', ln)
        if int(m_.group(1)) >= 1000 and m_.group(2).startswith('DATA '): data += [int(v) for v in m_.group(2)[5:].split(',')]
    check('installer: DATA = assembled code + checksum', bytes(data[:-1]) == code and data[-1] == sum(code) and len(data) == len(code) + 1)
    check('installer: every line <= 80 characters', max(len(l) for l in txt) <= 80, '(longest %d)' % max(len(l) for l in txt))
    c0, _ = assemble(); c1, _ = assemble({'DB': 0xFE, 'BM': 1})
    diff = [i for i in range(len(c0)) if c0[i] != c1[i]]
    pk = re.findall(r'POKE L\+(\d+),', '\n'.join(txt))
    check('installer: the PB0 patches are exactly the bytes that differ', sorted(int(v) for v in pk) == diff, '(%s)' % diff)
    ce161_tests()
    ml_tests()
    print('\ncode %d bytes (LOAD %d + SAVE %d); LOAD at RAM start + &100, SAVE at RAM start + &200 (NEW = RAM start + &300)' % (len(code), lab['SAVE'], len(code) - lab['SAVE']))
    print('ALL OK' if not FAILS else 'FAILED: ' + ', '.join(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
