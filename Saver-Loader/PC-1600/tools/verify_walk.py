#!/usr/bin/env python3
"""Emulator test of asm/tst_walk.asm (the read-only program chain walker used by Basic/tst_chain.bas).
The memory model: page 2 (8000H-BFFFH) shows one of the banks 0-7 chosen by bits 4-6 of port 31H; the ADTBL entries at F1D6-F1DA
(TITLE + block) give the bank bits of the blocks; internal RAM is C000H-FFFFH. Needs z80asm and: pip install z80
Usage: python3 tools/verify_walk.py"""
import os, subprocess, sys, tempfile
import z80

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = 0xEF00
CODE = 0xEC00


def assemble():
    with tempfile.TemporaryDirectory() as d:
        b = os.path.join(d, 'w.bin')
        r = subprocess.run(['z80asm', '-o', b, os.path.join(ROOT, 'asm', 'tst_walk.asm')], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        return open(b, 'rb').read()


class Rig:
    def __init__(self, code):
        m = self.m = z80.Z80Machine()
        mem = bytearray(65536)
        mem[CODE:CODE + len(code)] = code
        mem[0xF600:0xF607] = bytes([0xCD, CODE & 255, CODE >> 8, 0x76, 0, 0, 0])      # CALL walk; HALT
        m.set_memory_block(0, bytes(mem))
        m.pc = 0xF600; m.sp = 0xF500
        self.banks = [bytearray(0x4000) for _ in range(8)]
        self.port31 = 0x06              # page 1 = bank 3, page 2 = bank 0
        self.cur = (self.port31 >> 4) & 7
        self.rom = bytes((i * 7 + 3) & 255 for i in range(0x4000))      # a recognizable page 0
        m.memory[0:0x4000] = self.rom
        m.memory[0x8000:0xC000] = self.banks[self.cur]
        m.set_output_callback(self.on_out); m.set_input_callback(self.on_in)
        self.log = []

    def on_out(self, a, v):
        if a & 255 == 0x31:
            nb = (v >> 4) & 7
            self.banks[self.cur][:] = self.m.memory[0x8000:0xC000]
            self.cur = nb
            self.m.memory[0x8000:0xC000] = self.banks[nb]
            self.port31 = v
            self.log.append(v)

    def on_in(self, a):
        if a & 255 == 0x31:
            return self.port31
        return 0xFF

    def run(self):
        self.m.ticks_to_stop = 400_000_000
        for _ in range(4000):
            self.m.run()
            if self.m.halted:
                return
        raise RuntimeError('did not finish')

    def bank(self, n):
        if n == self.cur:
            self.banks[n][:] = self.m.memory[0x8000:0xC000]
        return self.banks[n]


def swap_start(a):                      # an address -> the two bytes of PRGSTART / PRGEND (PC-1500 notation: high^80, low)
    return bytes([(a >> 8) ^ 0x80, a & 255])


def lines(first, n, size, rnd_start=0x41):
    """n lines of the number first, first+10, ...: each length byte = size (token bytes + CR)"""
    out = bytearray()
    for k in range(n):
        no = first + 10 * k
        out += bytes([no >> 8, no & 255, size]) + bytes([(rnd_start + k + j) & 0x7F | 0x20 for j in range(size - 1)]) + b'\r'
    return out


def res(r):
    m = r.m.memory
    g = lambda o, n=1: int.from_bytes(bytes(m[RES + o:RES + o + n]), 'little')
    d = dict(status=g(0), title=g(1), start=g(2, 2), sblk=g(4), end=g(5, 2), eblk=g(7), lines=g(8, 2), blocks=g(0xB), bytes=g(0xC, 3),
             last=(m[RES + 0xF] << 8) + m[RES + 0x10], fin=g(0x11, 2), fblk=g(0x13), port0=g(0x14), agree=g(0x18))
    d['rec'] = []
    for i in range(d['blocks']):
        o = 0x20 + 12 * i
        d['rec'].append(dict(blk=m[RES + o], ent=m[RES + o + 1], port=m[RES + o + 2], first=g(o + 3, 2), mark=g(o + 5, 2), lines=g(o + 7, 2),
                             firstno=(m[RES + o + 9] << 8) + m[RES + o + 10]))
    return d


def setup_s0(r, adtbl, sblk, eblk, start, end):
    m = r.m.memory
    for i, v in enumerate(adtbl):
        m[0xF1D6 + i] = v
    m[0xF1D5] = 0
    m[0xF02B] = sblk; m[0xF02C] = eblk
    m[0xF865:0xF867] = swap_start(start); m[0xF867:0xF869] = swap_start(end)


def place(r, addr, bank, data):
    """write data at addr: 8000-BFFF -> the physical bank, else internal RAM"""
    if addr >= 0xC000:
        r.m.memory[addr:addr + len(data)] = data
    else:
        b = r.bank(bank)
        b[addr - 0x8000:addr - 0x8000 + len(data)] = data
        if r.cur == bank:
            r.m.memory[0x8000:0xC000] = b


ok = True
def check(name, cond, extra=''):
    global ok
    print(('ok    ' if cond else 'WRONG ') + name + (' ' + extra if extra else ''))
    ok &= bool(cond)


if __name__ == '__main__':
    code = assemble()
    print('walker %d bytes at %04X-%04X (results at %04X)' % (len(code), CODE, CODE + len(code) - 1, RES))
    assert CODE + len(code) <= RES

    # 1. bare PC-1600: the program in internal RAM, block 5
    r = Rig(code)
    prog = lines(10, 40, 12) + bytes([0xFF])
    start = 0xC0C5; end = start + len(prog) - 1
    place(r, start, 5, prog)
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, start, end)
    r.run(); d = res(r)
    check('bare: end address reached at the FF mark, 40 lines, bytes', d['status'] == 1 and d['lines'] == 40 and d['bytes'] == 40 * 15 and d['last'] == 400 and d['blocks'] == 1, str(d['status']))
    check('bare: pointers agree, final address = FF', d['agree'] == 1 and d['fin'] == end, hex(d['fin']))
    check('bare: port 31H restored, no switching', r.port31 == 0x06 and set(r.log) <= {0x06})
    check('bare: first 8 bytes and ROM signature snapshot', bytes(r.m.memory[RES + 0xCE:RES + 0xD6]) == bytes(prog[:8]) and
          bytes(r.m.memory[RES + 0xD6:RES + 0xDE]) == r.rom[0x188B:0x1893] and bytes(r.m.memory[RES + 0xEE:RES + 0xF6]) == r.rom[0x2339:0x2341])

    # 2. a 32 KB module: the program runs through the blocks 4 and 5 (banks 1 and 2), the first block ends with 0000
    r = Rig(code)
    adt = [0, 0, 0, 0x10, 0x20]
    start = 0x80C5
    blk4 = bytearray(); k = 0; no = 10
    while 0x80C5 + len(blk4) + 20 < 0xC000 - 2:
        blk4 += lines(no, 1, 17); no += 10; k += 1
    n4 = k
    blk4 += bytes([0, 0])
    blk5 = lines(no, 300, 20) + bytes([0xFF])
    end = 0x8000 + len(blk5) - 1
    place(r, start, 1, bytes(blk4)); place(r, 0x8000, 2, bytes(blk5))
    setup_s0(r, adt, 4, 5, start, end)
    r.run(); d = res(r)
    tot = n4 + 300
    check('module: 2 blocks, %d lines' % tot, d['status'] == 1 and d['lines'] == tot and d['blocks'] == 2 and d['last'] == 10 * tot,
          str((d['status'], d['lines'], d['blocks'])))
    check('module: bytes', d['bytes'] == n4 * 20 + 300 * 23, str(d['bytes']))
    a, b = d['rec']
    check('module: record 1 (block 4, bank 1, mark)', a['blk'] == 4 and a['ent'] == 0x10 and a['port'] & 0x70 == 0x10 and a['first'] == 0x80C5 and a['mark'] == 0x80C5 + n4 * 20
          and a['lines'] == n4 and a['firstno'] == 10, str(a))
    check('module: record 2 (block 5, bank 2)', b['blk'] == 5 and b['ent'] == 0x20 and b['port'] & 0x70 == 0x20 and b['first'] == 0x8000 and b['mark'] == 0
          and b['lines'] == 300 and b['firstno'] == 10 * (n4 + 1), str(b))
    check('module: pointers agree, port restored', d['agree'] == 1 and r.port31 == 0x06, hex(r.port31))
    check('module: switches made', r.log[0] == 0x16 and 0x26 in r.log, str([hex(x) for x in r.log[:4]]))

    # 3. the end address ends the walk even without an FF mark (status 1); an empty program (FF at the start)
    r = Rig(code)
    prog = lines(10, 5, 8)
    start = 0xC0C5; end = start + len(prog)
    place(r, start, 5, prog + bytes([0x77, 0x77]))
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, start, end)
    r.run(); d = res(r)
    check('no mark: ends at the end address (status 1), 5 lines', d['status'] == 1 and d['lines'] == 5 and d['agree'] == 1, str(d['status']))
    r = Rig(code)
    place(r, 0xC0C5, 5, bytes([0xFF]))
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, 0xC0C5, 0xC0C5)
    r.run(); d = res(r)
    check('empty program: status 1 at once, 0 lines', d['status'] == 1 and d['lines'] == 0 and d['blocks'] == 1, str(d))

    # 4. a program module in S1 (TITLE = 1): start / end from F019H
    r = Rig(code)
    prog = lines(100, 7, 9) + bytes([0xFF])
    mod = 0x8100
    place(r, mod, 3, prog)
    m = r.m.memory
    m[0xF1D5] = 1; m[0xF1D6 + 2] = 0x30
    m[0xF019:0xF01F] = bytes([mod & 255, mod >> 8, 3, (mod + len(prog) - 1) & 255, (mod + len(prog) - 1) >> 8, 3])
    r.run(); d = res(r)
    check('S1 module: 7 lines', d['status'] == 1 and d['lines'] == 7 and d['title'] == 1 and d['start'] == mod, str(d))

    # 5. damaged: a line of length 0, and a program that runs up to F000H
    r = Rig(code)
    place(r, 0xC0C5, 5, bytes([0, 10, 0, 13]))
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, 0xC0C5, 0xC0CF)
    r.run(); d = res(r)
    check('length 0: status 4', d['status'] == 4, str(d['status']))
    r = Rig(code)
    place(r, 0xF100, 5, bytes([0, 10, 5, 65, 66, 67, 68, 13]))
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, 0xF100, 0xFFFF)
    r.run(); d = res(r)
    check('reaches F000H: status 5', d['status'] == 5 and d['lines'] == 1, str(d['status']))

    # 6. run twice: the result area is cleared each time
    r = Rig(code)
    prog = lines(10, 3, 5) + bytes([0xFF])
    place(r, 0xC0C5, 5, prog)
    setup_s0(r, [0, 0, 0, 0, 0], 5, 5, 0xC0C5, 0xC0C5 + len(prog) - 1)
    r.run(); r.m.pc = 0xF600; r.m.halted = False; r.m.sp = 0xF500
    r.run(); d = res(r)
    check('second run gives the same: 3 lines, 1 block', d['lines'] == 3 and d['blocks'] == 1 and d['status'] == 1 and d['port0'] == 6, str(d))

    print('ALL OK' if ok else 'FAILED')
    sys.exit(0 if ok else 1)
