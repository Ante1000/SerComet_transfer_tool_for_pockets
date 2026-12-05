# PC-1600 SL — what the ROM already does (analysis of the disassembled ROM, "NEW revision")

Source: the disassemblies `PC1600-P0-B0`, `PC1600-P1-B0`, `PC1600-P1-B3`, `PC1600-P1-B3B` (hidden BASIC ROM),
`PC1600-P2-B6`, `PC1600-LH5803-C000-FFFF`. Addresses below are those of this ROM revision. Only the entries
of the fixed jump table (0000-0322) are the same in every revision; the addresses inside bank 3b are NOT
guaranteed on another revision, so the SL must not CALL them, it must **port** the algorithm (the code is small).

## 1. The ROM's own LOAD / SAVE are exactly the chain-aware sequencer we need

`SAVE "dev:file"` (binary, without `,A`) and `LOAD "dev:file"` (binary file = `FF` + 16-byte header) walk and fill
the whole program area, across all the banks, with the routines below (bank 3b, 4000-7FFF, port 3DH b2 = 0):

| ROM routine | address | what it does |
|---|---|---|
| `K_SAVE` | 6C87 | SAVE; binary mode = raw lines, ends with `FF 00 00` |
| `K_LOAD` | 6E22 | LOAD; first byte `FF` + valid header = binary, else ASCII lines |
| `PRGRANGE` | 7098 | `XX` (FA00) = program start, `FA02` = start block, `FA03` = end address, `FA05` = end block; maps the start block into page 2 |
| `SAVENEXTLN` | 6C5E | returns the next line (DE -> bytes, B = len+3); at line number `0000` goes to the next block (`FA02`+1, `SELPRGBANK`, address 8000); at `FF` it returns the end text once |
| `LOADRANGE` | 70E5 | like PRGRANGE, but the end limit = just below the variable area (`VARPTRL`:00 - 1, block 5) for S0, or the module end for S1/S2 |
| `LOADSTORE` | 6F59 | stores one line at `XX`; if `XX + len + 2` passes BFFF in a banked block: writes `00 00`, `FA02`++, `SELPRGBANK`, `XX` = 8000; last block: compared with the end limit, else error 22 |
| `LOADEND` | 6FC6 | writes `FF` at `XX`; S0: `PRGEND` (F867/8, bytes swapped, b15 inverted) and `PRGBANKE` (F02C) := end, then if the variables now lie below the program end, `VARPTR` := `VARPTRL`:00 (variables lost); S1/S2: end into the module entry and the length into the module header; then `PRGRESET` |
| `PRGRESET` | 704E | `PRGADR` (02F4, fixed entry) -> FE3C-FE41, `CURTOP` (F89E) := start, `LBCUR` (F1C1) := start bank |
| `SELPRGBANK` | 7BB5 | block A -> `(TITLE + A) & 70H` -> bits 6-4 of port 31H (page 2); empty entry (0): no change |

`SELPRGBANK`, `SAVEBANK`/`RESTBANK` (save/restore port 31H at FE61) are 5-15 bytes each. The fixed jump table gives
`TADCNV` 02D4 (C = logical bank, DE = address -> A = page-2 bits, CY = no switching), `LOGEND` 02DA, `PRGADR` 02F4.

**Program format (confirmed by the ROM code):** line = number (2, high first), length L (1), L bytes ending with `0D`;
total L + 3. `FF` in the high byte of a line number = end of the program. `00 00` = end of this block, the program goes on at 8000
of the next block. S0 blocks have consecutive TITLE (ADTBL, F1D6-F1DA) indices (`SMAPS0` fills them one after another;
`S0MTB` = F02A first index; `PRGBANKS` F02B / `PRGBANKE` F02C = start / end block).

`LOAD` replaces the program from `PRGSTART`; no `NEW` is needed. It does not stop at the variables: it overwrites them and
`LOADEND` resets `VARPTR` when they are hit. The limit follows the allocations below F000 automatically (our block).
`NEXTLINEB` 5D5D (jump table 02EE "NXTADR") also steps over `FF` filler bytes and across the blocks; not needed for the SL.

The screen editor stores a typed line with `STORELINE` (P1-B0 443D, state of the editor in `LISTBUF` FBB0, `EDLEN` FE05, `EDLINENO`
FE06, history FE19-FE21): it needs the editor state and gives nothing that `LOADSTORE` does not. Not usable, not needed.

## 2. Design on this basis

The file format of the SL stays as in V4.0 (raw program lines, no `FF`, then one checksum byte, the end = 0.5 s silence), so the host
tools do not change. Both routines (`CALL &EC00` SAVE / `CALL &ED00` LOAD in the module-3 block) are ports of the ROM routines:

**SAVE** (the TX bit timing is ours, so any work between lines is allowed):
```
PRGRANGE (port: from PRGSTART/PRGBANKS/PRGEND/PRGBANKE, or the S1/S2 entry by TITLE);  sum = 0
loop: SAVENEXTLN logic: at end -> done; FF -> done; 0000 -> next block (SELPRGBANK, XX=8000); else send L+3 bytes, sum += each
send sum; restore port 31H, OPC, interrupts
```
**LOAD** (the RX loop has no spare time at 19200 bps, see 3):
```
LOADRANGE;  for each line: read 3 header bytes, then L bytes into INBUF (F21D, the ROM uses it too);
LOADSTORE logic (fit? close the block with 00 00, next block, 8000; last block: end limit -> error 4);  sum;
at the end: checksum test, LOADEND logic (FF, PRGEND, PRGBANKE, VARPTR, PRGADR, CURTOP, LBCUR)
error 2/4: LOADEND with nothing stored (= NEW)
```
Estimated size: SAVE about 220-260 B, LOAD about 380-460 B (the UART part exists: 176 + 213 B) — fits in the 1024 B block.

## 3. The one real risk: receive timing, and the decision (9600 bps + a line delay)
The RX is bit-banged (PB2). V4.0 stores one byte in ~60 T between the stop bit middle and the next start edge (78 T at 19200, 3 MHz).
`LOADSTORE` needs the whole line and ~0.2-0.9 ms (LDIR 21 T/byte, up to ~130 B) and a block close adds ~100 T, so it cannot run between the bytes of a line.
**Decision (the user): one fixed, safe speed of 9600 bps, and the host may insert a delay after every program line (it knows the line boundaries: number, length, data).** SerComet will be adapted accordingly.
* 9600 bps: a bit = 312 T, a byte = 3125 T = 1.04 ms (the half-bit slack after the stop bit middle is ~156 T).
* Delay chosen: **2 ms after every program line** (the worst line store, LDIR 133 B + the bookkeeping, is ~1 ms = 3000 T; 2 ms leaves 100 % margin; 40 KB = ~2500 lines = +5 s on top of 43 s of data at 9600).
* No other speed in the chain-aware LOAD / SAVE (the baud-rate patching of the installer disappears; SAVE has no timing problem but keeps the same speed so one setting serves both).
* Idea to keep in reserve: when the free space in the block at the line boundary is below the longest possible line (~136 B), close the block early (`00 00`, next block, `XX` = 8000) **during the pause**, so that the stores of a line never have to change the bank in the middle of the bytes. The ROM accepts it (every `0000` ends a block), the waste is at most 136 B per block.
* Considered and not chosen: a busy signal on PC7 (needs host firmware support).

## 4. Open points to check before / while coding (all cheap)

* the exact S0 block list on the real machine in each configuration: **T16** (`Basic/tst_chain.bas` with the read-only walker `asm/tst_walk.asm`, see `TESTS_modules.md`): the blocks, the `0000` marks, ADTBL, S0, VARPTR, PRGSTART / PRGEND and the ROM signature (the walker walks the program exactly as the ROM's SAVE does and was verified in an emulator, `tools/verify_walk.py`);
* block 5 = internal RAM: after a block close the ROM sets `XX` = 8000 even for block 5 (the check of `LOADSTORE` for block 5 is skipped, the ROM marks it `***?`) —
  port it 1:1 and test with the 32 KB module and CE-1600M (long program that spills over);
* S1/S2 (program modules): `LOADEND` writes the length into the module header (+5/+6) and the attribute bit; the write protection (`WPTITLE`, `PASWPTST`, error 24) is checked by `K_LOAD`;
  first version: S0 only (TITLE = 0), error for TITLE > 0;
* interrupts: bit-banging runs under `DI` as now; `RESTBANK` before `EI`.

## 5. Result: SL V5.0 (`asm/uart1600_sl5.asm`, 475 bytes, `Basic/sl_v5.0.txt`)
Since the user's ROM is the OLD revision (T16: signatures match) and the ROM images (OLD and NEW) are available, the SL **calls the ROM routines** (hidden BASIC ROM = page 1 with port 31H bits 1-3 = 3 and
port 3DH = 0, as the ROM's own `CALLB3BX` does; both ports and the mirror F07DH are restored): `PRGRANGE`, `SAVENEXTLN`, `LOADRANGE`, `LOADSTORE`, `LOADEND`; the five addresses are in a jump table at ECF0H that the BASIC installer patches
(OLD: 7098 6C5E 70E5 6F59 6FC6, NEW: 71B3 6D79 7200 7074 70E1; the installer recognizes the revision by 4 bytes of page 0, otherwise it refuses). Own code: the commons frame (registers, ports, DI), the TX byte (9600 bps), the RX byte, the line buffer
(EE00H, up to 259 B) and the glue. SAVE: `PRGRANGE`, then `SAVENEXTLN` until Z (end) - the lines are sent as they come, one checksum byte. LOAD: a line is received into the buffer (3 header bytes + length bytes, no work between the bytes except the store and the sum),
then `LOADSTORE` stores it (closing the block with `00 00` and going to the next one when it does not fit), at the end the checksum is tested and `LOADEND` finishes (FF, PRGEND, PRGBANKE, VARPTR, FE3C, CURTOP, LBCUR);
after an error 2 / 4 the program area is made empty (`PRGRANGE` + `LOADEND` without a line).
**Tested** (`tools/verify_sl5.py`, a Z-80 emulator with the REAL ROM images of both revisions; the images are not in the repository): SAVE and LOAD in the internal RAM, a chain of two blocks (banks 1 and 2, `0000` mark, 719 lines), round trip LOAD then SAVE,
lines of 250 bytes over the block end, wrong checksum, nothing received, does not fit (error 22 of the ROM -> status 4), a file that stops inside a line; the bit rate window of the receiver 0.95-1.05 of 9600 bps, SAVE is read by an ideal receiver at 0.94-1.055.
**Host pause measured:** a line needs 0.5 ms (80 bytes: 1.0 ms, 133: 1.5 ms, 250: 2.0 ms) between its last byte and the first byte of the next one (`LDIR` of the ROM, 21 T per byte), so **3 ms after every line** is the rule (2500 lines = 7.5 s for 40 KB). A shorter pause gives status 2.
**Not tested on the PC-1600 yet:** everything above runs in the emulator only. Open: S1 / S2 (TITLE > 0) is handled by the same ROM routines but not tested; a program that spills from a module into block 5 (internal RAM): the ROM sets XX = 8000H after the block close
even for block 5 (`***?` in the ROM's own comment).
