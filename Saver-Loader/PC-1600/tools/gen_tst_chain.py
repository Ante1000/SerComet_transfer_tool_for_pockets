#!/usr/bin/env python3
"""Builds Basic/tst_chain.bas (the program chain / block map test of the PC-1600) from asm/tst_walk.asm (the walker is put into the
DATA lines). Needs z80asm. Usage: python3 tools/gen_tst_chain.py"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# the first 8 bytes of four ROM routines (page 0 of the PC-1600 ROM, "NEW revision" of the disassembly): PRGADR 188BH, LOGEND 157CH,
# TADCNV 1529H, SELLBANK 2339H
ROMSIG = [[213, 58, 213, 241, 205, 149, 24, 209], [245, 237, 91, 103, 248, 123, 238, 128],
          [62, 5, 185, 40, 24, 122, 254, 192], [230, 63, 79, 197, 205, 212, 2, 193]]


def assemble():
    with tempfile.TemporaryDirectory() as d:
        b = os.path.join(d, 'w.bin')
        r = subprocess.run(['z80asm', '-o', b, os.path.join(ROOT, 'asm', 'tst_walk.asm')], capture_output=True, text=True)
        if r.returncode:
            sys.exit(r.stderr)
        return open(b, 'rb').read()


code = assemble()
NN, SS = len(code), sum(code)
T = r'''10 REM CHAIN: A INSTALL X WALK W SHOW R COM1: S A+X+R
20 D = 1024 : C = 3 : R = &EF00 : CLS
30 PRINT "A INSTALL WALKER"
32 PRINT "X WALK PROGRAM"
34 PRINT "W SHOW  R COM1:"
36 PRINT "S SETUP A+X+R"
40 K$ = INKEY$ : IF K$ = "" THEN 40
50 CLS
60 IF K$ = "A" THEN 100
65 IF K$ = "X" THEN 200
70 IF K$ = "W" THEN 300
75 IF K$ = "R" THEN 500
80 IF K$ = "S" THEN 250
90 GOTO 40
100 PRINT "INSTALLING" : GOSUB 1000
105 IF E < 0 THEN 190
110 GOSUB 1100 : IF E < 0 THEN 190
120 PRINT "WALKER INSTALLED" : PRINT "CALL &EC00 WALKS"
190 GOSUB 900 : END
200 PRINT "WALKING" : GOSUB 700
205 IF P <> &EC00 THEN 215
210 IF Q - P = D THEN 220
215 PRINT "NO BLOCK, USE A" : GOTO 190
220 IF PEEK (&EC00) <> 245 THEN 225
222 CALL &EC00
224 PRINT "WALK DONE" : PRINT "STATUS ";PEEK (R) : GOTO 190
225 PRINT "NO WALKER, USE A" : GOTO 190
250 PRINT "SETUP" : GOSUB 1000
252 IF E < 0 THEN 190
254 GOSUB 1100 : IF E < 0 THEN 190
256 PRINT "WALKING" : CALL &EC00
258 PRINT "STATUS ";PEEK (R) : GOTO 500
300 GOSUB 1200 : IF E < 0 THEN 190
312 N = PEEK (R + 8) + 256 * PEEK (R + 9)
314 L = 256 * PEEK (R + 15) + PEEK (R + 16)
316 PRINT "ST";PEEK (R);" T";PEEK (R + 1);" LN";N
318 GOSUB 870 : PRINT "B";Y;" L";L
320 O = 2 : GOSUB 860 : Z = V : GOSUB 820
322 PRINT "START ";H$;"/";PEEK (R + 4)
324 O = 5 : GOSUB 860 : Z = V : GOSUB 820
326 PRINT "END   ";H$;"/";PEEK (R + 7)
328 GOSUB 900 : CLS
330 O = 17 : GOSUB 860 : Z = V : GOSUB 820
332 PRINT "FIN   ";H$;"/";PEEK (R + 19)
334 PRINT "AGREE ";PEEK (R + 24)
336 Z = PEEK (R + 20) : GOSUB 850 : PRINT "PORT31 ";B$
338 PRINT "MEM ";MEM : GOSUB 900 : CLS
340 N = PEEK (R + 11) : PRINT "BK EN FIRST MARK"
342 FOR J = 0 TO N - 1
344 O = 32 + 12 * J : Z = PEEK (R + O + 1) : GOSUB 850 : T$ = B$
346 O = O + 3 : GOSUB 860 : Z = V : GOSUB 820 : T$ = T$ + " " + H$
348 O = O + 2 : GOSUB 860 : Z = V : GOSUB 820
350 PRINT PEEK (R + 32 + 12 * J);" ";T$;" ";H$
352 IF J = 2 AND N > 3 THEN GOSUB 900 : CLS
354 NEXT J
356 GOSUB 900 : CLS
360 PRINT "BK LINES FIRSTNO"
362 FOR J = 0 TO N - 1
364 O = 32 + 12 * J : A = PEEK (R + O + 7) + 256 * PEEK (R + O + 8)
365 F = 256 * PEEK (R + O + 9) + PEEK (R + O + 10)
366 PRINT PEEK (R + O);" ";A;" ";F
367 IF J = 2 AND N > 3 THEN GOSUB 900 : CLS
368 NEXT J
370 GOSUB 900 : CLS
380 T$ = ""
382 FOR J = 0 TO 4 : Z = PEEK (R + 173 + J) : GOSUB 850
383 T$ = T$ + B$ : NEXT J
384 PRINT "ADTBL ";T$
386 T$ = ""
388 FOR J = 0 TO 3 : Z = PEEK (R + 148 + J) : GOSUB 850
389 T$ = T$ + " " + B$ : NEXT J
390 PRINT "S0";T$
392 Z = PEEK (R + 182) : GOSUB 850 : T$ = B$
394 O = 188 : GOSUB 862 : Z = V : GOSUB 820
396 PRINT "VL ";T$;" VP ";H$
398 O = 183 : GOSUB 862 : Z = V : GOSUB 820 : T$ = H$
400 O = 185 : GOSUB 862 : Z = V : GOSUB 820
402 PRINT "PS ";T$;" PE ";H$
404 GOSUB 900 : CLS
410 M = 0 : GOSUB 440 : GOTO 190
500 SETCOM "COM1:",1200,8,N,1,N,N : INIT "COM1:",512
510 SETDEV "COM1:",KI,PO
520 PRINT "REPORT TO COM1:"
530 GOSUB 1200 : IF E < 0 THEN 190
540 LPRINT "CHAIN MEM ";MEM
542 LPRINT "ST ";PEEK (R);" TITLE ";PEEK (R + 1)
544 O = 2 : GOSUB 860 : Z = V : GOSUB 820
545 LPRINT "START ";H$;" BLK ";PEEK (R + 4)
546 O = 5 : GOSUB 860 : Z = V : GOSUB 820
547 LPRINT "END ";H$;" BLK ";PEEK (R + 7)
548 N = PEEK (R + 8) + 256 * PEEK (R + 9)
550 GOSUB 870 : LPRINT "LINES ";N;" BYTES ";Y
552 LPRINT "LAST ";256 * PEEK (R + 15) + PEEK (R + 16)
554 O = 17 : GOSUB 860 : Z = V : GOSUB 820
556 LPRINT "FIN ";H$;" BLK ";PEEK (R + 19);" AGREE ";PEEK (R + 24)
558 Z = PEEK (R + 20) : GOSUB 850 : LPRINT "PORT31 ENTRY ";B$
560 FOR J = 0 TO PEEK (R + 11) - 1
562 O = 32 + 12 * J : Z = PEEK (R + O + 1) : GOSUB 850 : T$ = B$
564 Z = PEEK (R + O + 2) : GOSUB 850 : T$ = T$ + " " + B$
566 O = O + 3 : GOSUB 860 : Z = V : GOSUB 820 : T$ = T$ + " " + H$
568 O = O + 2 : GOSUB 860 : Z = V : GOSUB 820 : T$ = T$ + " " + H$
570 LPRINT "REC ";PEEK (R + 32 + 12 * J);" ";T$
572 O = 32 + 12 * J : A = PEEK (R + O + 7) + 256 * PEEK (R + O + 8)
573 F = 256 * PEEK (R + O + 9) + PEEK (R + O + 10)
574 LPRINT "  LINES ";A;" FIRSTNO ";F
575 NEXT J
580 B = R + 128 : Y = &F015 : N = 24 : GOSUB 650
582 B = R + 152 : Y = &F1C1 : N = 26 : GOSUB 650
584 B = R + 178 : Y = &F860 : N = 10 : GOSUB 650
586 B = R + 188 : Y = &F899 : N = 7 : GOSUB 650
588 B = R + 195 : Y = &FE3C : N = 6 : GOSUB 650
590 B = R + 201 : Y = &F3BC : N = 3 : GOSUB 650
592 B = R + 204 : Y = &F0AE : N = 2 : GOSUB 650
594 LPRINT "PROGRAM START"
596 O = 2 : GOSUB 860 : Y = V : B = R + 206 : N = 8 : GOSUB 650
597 LPRINT "ROM NOW"
598 B = R + 214 : Y = &188B : N = 8 : GOSUB 650
599 B = R + 222 : Y = &157C : N = 8 : GOSUB 650
600 B = R + 230 : Y = &1529 : N = 8 : GOSUB 650
601 B = R + 238 : Y = &2339 : N = 8 : GOSUB 650
602 M = 1 : GOSUB 440
603 LPRINT "ROM 0000" : B = 0 : Y = 0 : N = 32 : GOSUB 650
604 LPRINT "ROM JUMPS" : B = &2D4 : Y = &2D4 : N = 80 : GOSUB 650
606 PRINT "REPORT DONE" : GOTO 190
440 RESTORE 5900
442 FOR G = 0 TO 3 : F = 0
444 FOR J = 0 TO 7 : READ X
446 IF PEEK (R + 214 + 8 * G + J) <> X THEN LET F = 1
448 NEXT J
450 IF G = 0 THEN LET T$ = "188B"
452 IF G = 1 THEN LET T$ = "157C"
454 IF G = 2 THEN LET T$ = "1529"
456 IF G = 3 THEN LET T$ = "2339"
458 U$ = "SAME" : IF F = 1 THEN LET U$ = "DIFF"
460 IF M = 0 THEN PRINT "ROM ";T$;" ";U$
462 IF M = 1 THEN LPRINT "ROM ";T$;" ";U$
464 NEXT G : RETURN
650 FOR G = 0 TO INT ((N - 1) / 8)
655 Z = Y + 8 * G : GOSUB 820 : T$ = H$ : U$ = ""
660 FOR K = 0 TO 7
665 IF 8 * G + K >= N THEN 680
667 Z = PEEK (B + 8 * G + K) : GOSUB 850
670 IF K < 4 THEN LET T$ = T$ + " " + B$
672 IF K > 3 THEN LET U$ = U$ + " " + B$
680 NEXT K : LPRINT T$;U$ : NEXT G : RETURN
700 P = PEEK (&F02E + 2 * C) + 256 * PEEK (&F02F + 2 * C)
710 Q = PEEK (&F02C + 2 * C) + 256 * PEEK (&F02D + 2 * C) : RETURN
820 W = INT (Z / 256) : U = Z - 256 * W
830 H$ = RIGHT$ ("0" + HEX$ (W), 2) + RIGHT$ ("0" + HEX$ (U), 2) : RETURN
850 B$ = RIGHT$ ("0" + HEX$ (Z), 2) : RETURN
860 V = PEEK (R + O) + 256 * PEEK (R + O + 1) : RETURN
862 V = PEEK (R + O) * 256 + PEEK (R + O + 1) : RETURN
870 Y = PEEK (R + 12) + 256 * PEEK (R + 13) : Y = Y + 65536 * PEEK (R + 14)
872 RETURN
900 K$ = INKEY$ : IF K$ = "" THEN 900
910 RETURN
1000 E = 0 : GOSUB 700 : IF Q - P = D THEN 1040
1010 L = D - 256 * INT (D / 256) : H = INT (D / 256)
1020 POKE &FD80, &11, L, H, &0E, C, &CD, &DF, 2, &C9
1030 CALL &FD80 : GOSUB 700
1040 IF P = &EC00 THEN RETURN
1050 Z = P : GOSUB 820 : PRINT "BLOCK AT ";H$ : E = -1 : RETURN
1100 E = 0 : S = 0 : RESTORE 5000
1110 FOR J = 0 TO @NM@ : READ X : I = &EC00 + J : POKE I, X : S = S + X
1115 NEXT J
1120 IF S = @SS@ THEN RETURN
1130 PRINT "DATA ERROR" : E = -1 : RETURN
1200 E = 0 : IF PEEK (R) < 1 THEN 1220
1210 IF PEEK (R) < 6 THEN RETURN
1220 PRINT "NO RESULTS" : PRINT "USE X" : E = -1 : RETURN
'''
T = T.replace('@NM@', str(NN - 1)).replace('@SS@', str(SS))
out = T.rstrip('\n').split('\n')
n = 5000
for i in range(0, NN, 16):
    out.append('%d DATA %s' % (n, ','.join(str(x) for x in code[i:i + 16]))); n += 10
assert n <= 5900
for i, sig in enumerate(ROMSIG):
    out.append('%d DATA %s' % (5900 + 10 * i, ','.join(str(x) for x in sig)))
out.sort(key=lambda l: int(l.split(' ', 1)[0]))
assert len({l.split(' ', 1)[0] for l in out}) == len(out), 'duplicate line number'
open(os.path.join(ROOT, 'Basic', 'tst_chain.bas'), 'w', newline='\n').write('\n'.join(out) + '\n')
print('Basic/tst_chain.bas: %d lines, walker %d bytes, sum %d' % (len(out), NN, SS))
