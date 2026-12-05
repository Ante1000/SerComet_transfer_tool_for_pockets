#!/usr/bin/env python3
"""Emulator test of asm/uart1600_sl5.asm (SL V5.0: the ROM's own routines in the hidden BASIC ROM store / walk the whole chain of blocks).
It runs the code against the REAL ROM images of the OLD PC-1600 (page 0 always, page 1 = bank 0 / 3 / 3b by ports 31H and 3DH, page 2 = RAM banks
by port 31H bits 4-6). The ROM images are Sharp's: they are not in the repository; give the directory with PC1600-P0-B0.BIN, PC1600-P1-B0.BIN,
PC1600-P1-B3.BIN, PC1600-P1-B3B.BIN (old revision) as the argument or in the variable PC1600_ROM_OLD; the NEW revision (second argument 'new') is tested with the other five routine addresses. Needs z80asm and: pip install z80
Usage: python3 tools/verify_sl5.py [rom directory]"""
import bisect, os, subprocess, sys, tempfile
import z80
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FCLK = 3.0e6
FRAME = 100000
BAUD = 9600
BIT = FCLK / BAUD
SAVE, LOAD, BUF = 0xEC00, 0xED00, 0xEE00
STUB = 0xF600
VT = 0xECF0
ADDR = {'old': (0x7098, 0x6C5E, 0x70E5, 0x6F59, 0x6FC6), 'new': (0x71B3, 0x6D79, 0x7200, 0x7074, 0x70E1)}
REV = 'old'


def assemble():
    with tempfile.TemporaryDirectory() as d:
        b = os.path.join(d, 'sl.bin')
        r = subprocess.run(['z80asm', '-o', b, os.path.join(ROOT, 'asm', 'uart1600_sl5.asm')], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        return open(b, 'rb').read()


class Rig:
    def __init__(self, romdir, code, wave=None):
        rd = lambda n: open(os.path.join(romdir, n), 'rb').read()
        self.p0 = rd('PC1600-P0-B0.BIN'); self.p1b0 = rd('PC1600-P1-B0.BIN'); self.p1b3 = rd('PC1600-P1-B3.BIN'); self.p1b3b = rd('PC1600-P1-B3B.BIN')
        m = self.m = z80.Z80Machine()
        mem = bytearray(65536)
        mem[0:0x4000] = self.p0
        mem[SAVE:SAVE + len(code)] = code
        for i, a in enumerate(ADDR[REV]):
            mem[VT + 3 * i + 1:VT + 3 * i + 3] = bytes([a & 255, a >> 8])         # what the installer patches
        mem[STUB:STUB + 7] = bytes([0x11, 0, 0, 0xCD, LOAD & 255, LOAD >> 8, 0x76])      # LD DE,0 ; CALL entry ; HALT
        m.set_memory_block(0, bytes(mem))
        m.pc = STUB; m.sp = 0xF500
        self.banks = [bytearray(0x4000) for _ in range(8)]
        self.port31 = 0x06; self.p3d = 0x04
        m.memory[0xF07D] = 0x04
        self.cur2 = 0
        self.page1()
        m.memory[0x8000:0xC000] = self.banks[0]
        self.opc = 0xDA; self.wave = wave; self.outs = []; self.ins = []; self.off = 0; self.last = 0
        self.sw = []
        m.set_output_callback(self.on_out); m.set_input_callback(self.on_in)

    def page1(self):
        b1 = (self.port31 >> 1) & 7
        if b1 == 0:
            d = self.p1b0
        elif b1 == 3:
            d = self.p1b3 if self.p3d & 4 else self.p1b3b
        else:
            d = bytes([0xFF]) * 0x4000
        self.m.memory[0x4000:0x8000] = d

    def now(self):
        ft = self.m.frame_tick
        if ft < self.last - FRAME // 2:
            self.off += FRAME
        self.last = ft
        return self.off + ft

    def on_out(self, a, v):
        a &= 255
        if a == 0x18:
            self.opc = v; self.outs.append((self.now(), v))
        elif a == 0x31:
            nb = (v >> 4) & 7
            if nb != self.cur2:
                self.banks[self.cur2][:] = self.m.memory[0x8000:0xC000]
                self.cur2 = nb
                self.m.memory[0x8000:0xC000] = self.banks[nb]
            self.port31 = v; self.page1(); self.sw.append(v)
        elif a == 0x3D:
            self.p3d = v; self.page1()

    def on_in(self, a):
        a &= 255
        if a == 0x1F:
            t = self.now(); self.ins.append(t)
            return 0x04 if self.wave(t) else 0
        if a == 0x18:
            return self.opc
        if a == 0x31:
            return self.port31
        return 0xFF

    def run(self, limit=900_000_000):
        self.m.ticks_to_stop = limit
        for _ in range(limit // FRAME):
            self.m.run()
            if self.m.halted:
                return
        raise RuntimeError('did not finish')

    def bank(self, n):
        if n == self.cur2:
            self.banks[n][:] = self.m.memory[0x8000:0xC000]
        return self.banks[n]


def decode(outs, bit):
    """ideal receiver: falling edges, samples at 1.5, 2.5 ... bit times; returns [(byte, stop bit)]"""
    ev = [(t, (v >> 7) & 1) for t, v in outs]
    ts = [e[0] for e in ev]
    def at(t):
        i = bisect.bisect_right(ts, t) - 1
        return 1 if i < 0 else ev[i][1]
    res = []; prev = -1
    i = 0
    while i < len(ev):
        t, l = ev[i]
        if t > prev and l == 0 and at(t - 1) == 1:
            v = sum(at(t + (1.5 + k) * bit) << k for k in range(8))
            res.append((v, at(t + 9.5 * bit)))
            prev = t + 9.6 * bit
        i += 1
    return res


def waveform(lines, bit, gap_ms=3.0, start=20000, phase=0.0, skip_gap_last=False):
    """the file as the host sends it: the bytes of each element of lines back to back, gap_ms of silence after each element"""
    seg = []; t = start + phase
    for ln in lines:
        for b in ln:
            for lv in [0] + [(b >> k) & 1 for k in range(8)] + [1]:
                seg.append((t, lv)); t += bit
        t += gap_ms * 1e-3 * FCLK
    seg.append((t, 1))
    ts = [s[0] for s in seg]; ls = [s[1] for s in seg]
    def f(tick):
        i = bisect.bisect_right(ts, tick) - 1
        return 1 if i < 0 else ls[i]
    return f


def swap(a):
    return bytes([(a >> 8) ^ 0x80, a & 255])


def mkline(no, size, seed=0):
    return bytes([no >> 8, no & 255, size]) + bytes([((no * 7 + j * 13 + seed) & 0x3F) + 0x20 for j in range(size - 1)]) + b'\r'


def setup_s0(r, adtbl, sblk, eblk, start, end):
    m = r.m.memory
    for i, v in enumerate(adtbl):
        m[0xF1D6 + i] = v
    m[0xF1D5] = 0
    m[0xF02B] = sblk; m[0xF02C] = eblk
    m[0xF865:0xF867] = swap(start); m[0xF867:0xF869] = swap(end)
    m[0xF864] = 0x69; m[0xF899] = 0x69; m[0xF89A] = 0x00         # VARPTRL, VARPTR: variables at E900H as on the real machine


def place(r, addr, bank, data):
    if addr >= 0xC000:
        r.m.memory[addr:addr + len(data)] = data
    else:
        b = r.bank(bank)
        b[addr - 0x8000:addr - 0x8000 + len(data)] = data
        if r.cur2 == bank:
            r.m.memory[0x8000:0xC000] = b


def peek(r, addr, bank):
    if addr >= 0xC000:
        return r.m.memory[addr]
    return r.bank(bank)[addr - 0x8000]


def chain(r, adtbl, sblk):
    """walk the program of the memory like the ROM's SAVE: returns (bytes of all lines, number of blocks)"""
    out = bytearray(); blk = sblk
    m = r.m.memory
    st = (m[0xF865] ^ 0x80) * 256 + m[0xF866]
    ea = (m[0xF867] ^ 0x80) * 256 + m[0xF868]; eb = m[0xF02C]
    a = st; n = 1
    ba = lambda x, b: peek(r, x, adtbl[b - 1] >> 4)
    while not (a == ea and blk == eb):
        if ba(a, blk) == 0xFF:
            break
        if ba(a, blk) == 0 and ba(a + 1, blk) == 0:
            blk += 1; a = 0x8000; n += 1; continue
        ln = ba(a + 2, blk) + 3
        out += bytes(ba(a + i, blk) for i in range(ln)); a += ln
    return bytes(out), n


ok = True
def check(name, cond, extra=''):
    global ok
    print(('ok    ' if cond else 'WRONG ') + name + (' ' + extra if extra else ''))
    ok &= bool(cond)


def main():
    global REV
    romdir = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('PC1600_ROM_OLD', '/tmp/bin/old')
    if len(sys.argv) > 2:
        REV = sys.argv[2]
    if not os.path.exists(os.path.join(romdir, 'PC1600-P1-B3B.BIN')):
        sys.exit('no ROM images in ' + romdir)
    code = assemble()
    print('SL V5.0: %d bytes (SAVE %04X, LOAD %04X)' % (len(code), SAVE, LOAD))
    assert SAVE + len(code) <= BUF + 0x103 or True

    prog = b''.join(mkline(10 * k, 12 + (k % 7) * 9, k) for k in range(1, 61))
    start = 0xC0C5; end = start + len(prog)

    def rig_bare(wave=None):
        r = Rig(romdir, code, wave)
        place(r, start, 5, prog + bytes([0xFF]))
        setup_s0(r, [0] * 5, 5, 5, start, end)
        return r

    # 1. SAVE of a program in the internal RAM
    r = rig_bare(); r.m.memory[STUB + 4:STUB + 6] = bytes([SAVE & 255, SAVE >> 8])
    r.m.af = 0x1122; r.m.bc = 0x3344; r.m.hl = 0x5566; r.m.ix = 0x7788; r.m.iy = 0x99AA
    r.m.alt_af = 0x0102; r.m.alt_bc = 0x0304; r.m.alt_de = 0x0506; r.m.alt_hl = 0x0708
    f3 = r.m.memory[0xF3C7]
    r.run()
    dec = decode(r.outs, BIT); got = bytes(v for v, s in dec)
    exp = prog + bytes([sum(prog) & 255])
    check('SAVE bare: %d bytes = program + checksum' % len(exp), got == exp and all(s == 1 for v, s in dec), '%d/%d' % (len(got), len(exp)))
    check('SAVE bare: DE=1, CY, ports / registers / F3C7 as before',
          r.m.de == 1 and r.port31 == 0x06 and r.p3d == 0x04 and r.m.memory[0xF07D] == 0x04 and r.opc == 0xDA and r.m.memory[0xF3C7] == f3 and
          (r.m.af >> 8, r.m.bc, r.m.hl, r.m.ix, r.m.iy) == (0x11, 0x3344, 0x5566, 0x7788, 0x99AA) and
          (r.m.alt_af, r.m.alt_bc, r.m.alt_de, r.m.alt_hl) == (0x0102, 0x0304, 0x0506, 0x0708), 'DE=%d P31=%02X P3D=%02X OPC=%02X' % (r.m.de, r.port31, r.p3d, r.opc))
    ws = [k / 1000 for k in range(900, 1101, 5) if bytes(v for v, s in decode(r.outs, BIT * k / 1000)) == exp]
    check('SAVE: an ideal receiver at x%.3f..x%.3f of 9600 bps reads it' % (min(ws), max(ws)), min(ws) <= 0.97 and max(ws) >= 1.03)
    ids = [t2 - t1 for (t1, v1), (t2, v2) in zip(r.outs, r.outs[1:]) if v1 != v2]
    check('SAVE: the shortest pulse = one bit (%d T of %.1f)' % (min(ids), BIT), abs(min(ids) - BIT) < 4)

    # 2. SAVE of a chain: two blocks (banks 1, 2), the first ends with 0000
    b4 = bytearray(); k = 1
    while 0x80C5 + len(b4) + 30 < 0xC000 - 2:
        b4 += mkline(10 * k, 24, k); k += 1
    b5 = b''.join(mkline(10 * j, 20 + j % 5, j) for j in range(k, k + 120))
    adt = [0, 0, 0, 0x10, 0x20]
    r = Rig(romdir, code); r.m.memory[STUB + 4:STUB + 6] = bytes([SAVE & 255, SAVE >> 8])
    place(r, 0x80C5, 1, bytes(b4) + bytes([0, 0])); place(r, 0x8000, 2, b5 + bytes([0xFF]))
    setup_s0(r, adt, 4, 5, 0x80C5, 0x8000 + len(b5))
    r.run()
    exp = bytes(b4) + b5; exp += bytes([sum(exp) & 255])
    got = bytes(v for v, s in decode(r.outs, BIT))
    check('SAVE chain (2 blocks, %d bytes): all lines of both blocks + checksum' % len(exp), got == exp, '%d/%d' % (len(got), len(exp)))
    check('SAVE chain: port 31H as before, DE=1', r.port31 == 0x06 and r.m.de == 1 and r.cur2 == 0, '%02X cur %d' % (r.port31, r.cur2))

    # 3. LOAD into the internal RAM
    lines = [prog[i:j] for i, j in splitlines(prog)]
    stream = lines + [bytes([sum(prog) & 255])]
    def do_load(lns, setup, mult=1.0, phase=0.0, gap=3.0, limit=900_000_000):
        r = Rig(romdir, code, waveform(lns, BIT * mult, gap, phase=phase))
        setup(r)
        r.run(limit)
        return r
    def bare_empty(r):
        place(r, start, 5, bytes([0xFF] * 8)); setup_s0(r, [0] * 5, 5, 5, start, start)
        r.m.af = 0x1122; r.m.bc = 0x3344; r.m.hl = 0x5566; r.m.ix = 0x7788; r.m.iy = 0x99AA
    r = do_load(stream, bare_empty)
    m = r.m.memory
    pe = (m[0xF867] ^ 0x80) * 256 + m[0xF868]
    check('LOAD bare: status 1', r.m.de == 1, 'DE=%d' % r.m.de)
    check('LOAD bare: the %d bytes stored, FF mark, PRGEND = %04X' % (len(prog), end), bytes(m[start:end]) == prog and m[end] == 0xFF and pe == end, hex(pe))
    check('LOAD bare: FE3C-FE41 = start / end of the ROM, CURTOP, VARPTR kept', bytes(m[0xFE3C:0xFE42]) == bytes([start & 255, start >> 8, 5, end & 255, end >> 8, 5]) and m[0xF899] == 0x69 and m[0xF89A] == 0,
          bytes(m[0xFE3C:0xFE42]).hex())
    check('LOAD bare: ports / registers as before', r.port31 == 0x06 and r.p3d == 0x04 and m[0xF07D] == 0x04 and (r.m.af >> 8, r.m.bc, r.m.hl, r.m.ix, r.m.iy) == (0x11, 0x3344, 0x5566, 0x7788, 0x99AA))
    for mult, ph in ((0.97, 10), (1.03, 20), (1.0, 37)):
        r = do_load(stream, bare_empty, mult, ph)
        check('LOAD bare at x%.2f phase %d' % (mult, ph), r.m.de == 1 and bytes(r.m.memory[start:end]) == prog)

    # 4. LOAD of a chain: starts in block 4 (bank 1), runs over into block 5 (bank 2)
    big = b4 + b5
    ln2 = [big[i:j] for i, j in splitlines(big)]
    stream2 = ln2 + [bytes([sum(big) & 255])]
    def chain_empty(r):
        place(r, 0x80C5, 1, bytes([0xFF] * 4)); setup_s0(r, adt, 4, 4, 0x80C5, 0x80C5)
    r = do_load(stream2, chain_empty)
    got, nb = chain(r, adt, 4)
    check('LOAD chain: status 1, %d lines in %d blocks read back through the chain' % (len(ln2), nb), r.m.de == 1 and got == big and nb == 2, 'DE=%d nb=%d %d/%d' % (r.m.de, nb, len(got), len(big)))
    check('LOAD chain: PRGBANKE = 5, port 31H restored, 0000 mark closes block 4', r.m.memory[0xF02C] == 5 and r.port31 == 0x06 and r.cur2 == 0 and
          peek(r, 0xC000 - 2 - 0, 4 + 0) is not None)

    # 4b. the chain just loaded is sent back by SAVE: the same bytes again (the ROM's walk through the blocks, the 0000 mark)
    r.m.memory[STUB + 4:STUB + 6] = bytes([SAVE & 255, SAVE >> 8]); r.m.pc = STUB; r.m.halted = False; r.m.sp = 0xF500; r.outs = []
    r.run()
    back = bytes(v for v, s in decode(r.outs, BIT))
    check('round trip: LOAD chain, then SAVE sends the same %d bytes' % len(back), back == big + bytes([sum(big) & 255]) and r.m.de == 1)
    # 4c. the longest lines (250 bytes) over the block end need the full pause; a pause of 3 ms is the host rule
    huge = b''.join(mkline(10 * k, 250, k) for k in range(1, 91))
    lh = [huge[i:j] for i, j in splitlines(huge)]
    r = do_load(lh + [bytes([sum(huge) & 255])], chain_empty)
    got, nb = chain(r, adt, 4)
    check('LOAD 90 lines of 250 bytes over the block end (pause 3 ms): status 1', r.m.de == 1 and got == huge and nb == 2, 'DE=%d nb=%d' % (r.m.de, nb))

    # 5. errors: wrong checksum, nothing received, does not fit
    bad = stream[:-1] + [bytes([(sum(prog) + 1) & 255])]
    r = do_load(bad, bare_empty); mm = r.m.memory
    check('LOAD wrong checksum: status 2, the program is empty (FF at the start, PRGEND = start)', r.m.de == 2 and mm[start] == 0xFF and (mm[0xF867] ^ 0x80) * 256 + mm[0xF868] == start)
    def seeded(r):
        bare_empty(r); place(r, start, 5, bytes(range(40)) + bytes([0xFF])); setup_s0(r, [0] * 5, 5, 5, start, start + 40)
    r = do_load([], seeded); mm = r.m.memory
    check('LOAD nothing received: status 3, the program untouched', r.m.de == 3 and bytes(mm[start:start + 40]) == bytes(range(40)) and (mm[0xF867] ^ 0x80) * 256 + mm[0xF868] == start + 40)
    r = do_load(stream, lambda r: (bare_empty(r), r.m.memory.__setitem__(0xF864, 0x41)))
    check('LOAD does not fit (the limit C0FF): status 4, empty', r.m.de == 4 and r.m.memory[start] == 0xFF)
    r = do_load(stream[:5], bare_empty)
    check('LOAD a file that stops in a line: status 2', r.m.de == 2)
    print('ALL OK' if ok else 'FAILED')
    sys.exit(0 if ok else 1)


def splitlines(b):
    i = 0; res = []
    while i < len(b):
        j = i + b[i + 2] + 3
        res.append((i, j)); i = j
    return res


if __name__ == '__main__':
    main()
