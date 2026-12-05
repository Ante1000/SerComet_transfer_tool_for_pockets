#!/usr/bin/env python3
"""Builds Basic/sl_v5.0.txt (the BASIC installer of the Saver/Loader V5.0 for the PC-1600) from asm/uart1600_sl5.asm: the machine code is in the
DATA lines. The installer allocates the block of the module 3 (D = 1024: EC00H-EFFFH, it survives NEW / NEW0 / power off), recognizes the ROM
(OLD / NEW revision, 8 bytes of the page 0), patches the five routine addresses and prints the calls. Needs z80asm.
Usage: python3 tools/build_sl5.py"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDR = {'old': (0x7098, 0x6C5E, 0x70E5, 0x6F59, 0x6FC6), 'new': (0x71B3, 0x6D79, 0x7200, 0x7074, 0x70E1)}
# ROM check: 188BH (2 bytes, low first) and 157CH (2 bytes) of page 0
SIG = {'old': (0x7E09, 0x01FE), 'new': (0x3AD5, 0xEDF5)}


def assemble():
    with tempfile.TemporaryDirectory() as d:
        b = os.path.join(d, 'sl.bin')
        r = subprocess.run(['z80asm', '-o', b, os.path.join(ROOT, 'asm', 'uart1600_sl5.asm')], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        return open(b, 'rb').read()


def words(rev):
    out = []
    for a in ADDR[rev]:
        out += [a & 255, a >> 8]
    return out


if __name__ == '__main__':
    code = assemble()
    NN, SS = len(code), sum(code)
    T = r'''10 REM SL 5.0 PC-1600 INSTALLER
20 D = 1024 : C = 3 : CLS
30 PRINT "SL 5.0 9600 BPS"
32 PRINT "EMPTY MEM FIRST"
34 GOSUB 800
36 IF R = 0 THEN 70
40 PRINT "INSTALLING" : GOSUB 1000
42 IF E < 0 THEN 90
44 GOSUB 1100
46 IF E < 0 THEN 90
48 CLS
50 PRINT "SAVE: ADR &EC00"
52 PRINT "LOAD: ADR &ED00"
54 PRINT "X=1 OK 2 ERR"
56 PRINT "3 NIL  4 FULL"
60 GOTO 90
70 PRINT "UNKNOWN ROM"
72 PRINT "NOT INSTALLED"
90 END
700 P = PEEK (&F02E + 2 * C) + 256 * PEEK (&F02F + 2 * C)
710 Q = PEEK (&F02C + 2 * C) + 256 * PEEK (&F02D + 2 * C) : RETURN
800 V = PEEK (&188B) + 256 * PEEK (&188C)
802 W = PEEK (&157C) + 256 * PEEK (&157D)
804 R = 0 : X = 0
806 IF V = @OV@ THEN LET X = 1
808 IF W = @OW@ THEN LET X = X + 1
810 IF X = 2 THEN LET R = 1
812 X = 0
814 IF V = @NV@ THEN LET X = 1
816 IF W = @NW@ THEN LET X = X + 1
818 IF X = 2 THEN LET R = 2
819 RETURN
820 W = INT (Z / 256) : U = Z - 256 * W
830 H$ = RIGHT$ ("0" + HEX$ (W), 2) + RIGHT$ ("0" + HEX$ (U), 2) : RETURN
1000 E = 0 : GOSUB 700 : IF Q - P = D THEN 1040
1010 L = D - 256 * INT (D / 256) : H = INT (D / 256)
1020 POKE &FD80, &11, L, H, &0E, C, &CD, &DF, 2, &C9
1030 CALL &FD80 : GOSUB 700
1040 IF P = &EC00 THEN RETURN
1050 Z = P : GOSUB 820 : PRINT "BLOCK AT ";H$ : E = -1 : RETURN
1100 E = 0 : S = 0 : RESTORE 5000
1110 FOR J = 0 TO @NM@ : READ X : I = &EC00 + J : POKE I, X : S = S + X
1115 NEXT J
1120 IF S <> @SS@ THEN 1160
1130 IF R = 1 THEN RESTORE 5800
1132 IF R = 2 THEN RESTORE 5810
1140 FOR J = 0 TO 9 : READ X : K = INT (J / 2)
1142 I = &ECF1 + 3 * K + J - 2 * K
1145 POKE I, X : NEXT J
1150 RETURN
1160 PRINT "DATA ERROR" : E = -1 : RETURN
'''
    T = (T.replace('@NM@', str(NN - 1)).replace('@SS@', str(SS)).replace('@OV@', str(SIG['old'][0])).replace('@OW@', str(SIG['old'][1]))
         .replace('@NV@', str(SIG['new'][0])).replace('@NW@', str(SIG['new'][1])))
    out = T.rstrip('\n').split('\n')
    n = 5000
    for i in range(0, NN, 16):
        out.append('%d DATA %s' % (n, ','.join(str(x) for x in code[i:i + 16]))); n += 10
    assert n <= 5800
    out.append('5800 DATA ' + ','.join(str(x) for x in words('old')))
    out.append('5810 DATA ' + ','.join(str(x) for x in words('new')))
    out.sort(key=lambda l: int(l.split(' ', 1)[0]))
    assert max(len(l) for l in out) <= 75, max(out, key=len)
    open(os.path.join(ROOT, 'Basic', 'sl_v5.0.txt'), 'w', newline='\n').write('\n'.join(out) + '\n')
    print('Basic/sl_v5.0.txt: %d lines, code %d bytes, sum %d' % (len(out), NN, SS))
