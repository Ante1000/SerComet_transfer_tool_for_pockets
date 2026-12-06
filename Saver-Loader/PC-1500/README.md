# Saver/Loader for the Sharp PC-1500 and PC-1500A, 4800 bps

LOAD and SAVE of BASIC programs through the software UART (8N1, fixed 4800 bps; TX = PC7 pin 10, RX = PB2 pin 27 or PB0 pin 9, TTL levels),
for SerComet (target PC-1500, Software Serial). The routines work directly in the program memory. On the PC-1500 the code is lost by `NEW0` or `NEW 256` followed by a program (instead of `NEW &nnnn`), by a faulty `POKE` and when the batteries are out; on the PC-1500A it is in the separate ML RAM and survives `NEW0` and `NEW 256`.

![PC-1500A connected to the FTDI cable and SerComet](../../img/connection1_pc1500_ftdi_sercomet.png)

| File | Contents |
|---|---|
| `Basic/sl1500_pc1500a.txt`, `wav/sl1500_pc1500a.wav` | installer for the **PC-1500A**: the code goes to the machine language RAM `&7C10` / `&7D00`; **no `NEW &nnnn` needed**, survives `NEW` and `NEW0`. Tape name `SL1500A` |
| `Basic/sl1500_pc1500.txt`, `wav/sl1500_pc1500.wav` | installer for the **PC-1500** with a RAM module (CE-151, CE-155, CE-159, CE-161, 32 KB...; the RAM is read from the machine, nothing to choose): the code goes to the program RAM, **`NEW &nnnn` after every `NEW0`**. Tape name `SL1500` |
| `asm/uart1500_sl.asm` | the source (LH5801) of LOAD and SAVE |
| `tools/lh5801asm.py`, `tools/build_sl1500.py` | a small LH5801 assembler and the installer builder (`python3 tools/build_sl1500.py pc1500` / `pc1500a`) |
| `tools/pc1500_bas2wav.py` | BASIC text to a tape recording (WAV) for `CLOAD`: `python3 tools/pc1500_bas2wav.py Basic/sl1500_pc1500a.txt wav/sl1500_pc1500a.wav SL1500A` (44.1 kHz, 8 bit, 8 s leader tone, about 2.5 minutes). The tokens CLS, DATA, READ, RESTORE and STEP were added to the tool; the tokenizer reproduces the program of the earlier `sl1500.wav` byte for byte |
| `tools/verify_sl1500.py` | simulator test of SAVE, LOAD and the installers (about 90 s, Python 3 only) |


## PC-1500A: `Basic/sl1500_pc1500a.txt`

The PC-1500A has 1 KB of RAM for machine language programs at `&7C00`-`&7FFF`.
1. `NEW0`, enter (or `CLOAD` the tape `SL1500A`) the installer, `RUN`. The RAM expansion does not matter (bare, CE-155, CE-161, 32 KB): the installer needs nothing of it.
2. ENTER for RX on PB2 (`0` for PB0). It checks that `&7FFF` is a RAM of its own (writes the complement and checks that `&7BFF` does not change; on a PC-1500 without A it stops with
   `NO ML RAM AT &7C00`), POKEs 280 bytes, reads back every byte (`ML RAM WRITE ERROR`) and checks the sum of the DATA. Then it shows `SL1500 READY 4800 PB2` (or PB0),
   `LOAD CALL &7C10 NEW 1ST`, `SAVE CALL &7D00` and `SURVIVES NEW AND NEW0`.
3. **Save** (PC-1500A to SerComet): `CALL &7D00` (RUN mode). (TEST:`X=0 : CALL &7D00,X` gives X = 1 when done.)
4. **Load** (SerComet to the PC-1500A): `NEW`, `CALL &7C10`, then Send in SerComet within 30 s. (TEST: `X=0 : CALL &7C10,X`: 1 = loaded, 2 = checksum error,
   3 = nothing received (or BREAK), 4 = does not fit; after 2 or 4 the memory is left empty.) **The BREAK key ends the waiting of LOAD** (see below).

The code stays after `NEW`, `NEW0`, `NEW &n` and after switching the machine off (it is lost with `ALL RESET` or when the batteries are out; keep the tape).
The BASIC memory is not reduced.

## PC-1500 with a RAM module: `Basic/sl1500_pc1500.txt`

The PC-1500 needs a RAM module (CE-151 4 KB, CE-155 / CE-159 8 KB, CE-161 / CE-163 16 KB or 32 KB): the installer reads the start and the top of the RAM from the machine
(`PEEK &7863`, `PEEK &7864`) and stops with `NEED RAM MODULE` when the RAM is smaller than 4 KB. The code goes to the program RAM:
**LOAD at RAM start + `&100`, SAVE at RAM start + `&200`, the BASIC from RAM start + `&300`**. `NEW0` puts the start of the BASIC to RAM start + `&C5`, where it would
overwrite the code with the first lines, so **after every `NEW0` the command `NEW &nnnn` (nnnn = RAM start + `&300`) is needed** (and not the `NEW 256` of the CE-161 manual). `NEW0`,
`NEW 256` and `NEW &n` write only one byte (the end marker `FFH` at the start of the BASIC program) and change the pointers (measured on a CE-161); they erase nothing.

| RAM | RAM start | `NEW` after `NEW0` | LOAD | SAVE |
|---|---|---|---|---|
| PC-1500A without a module (6 KB) | `&4000` | `NEW &4300` | `CALL &4100` | `CALL &4200` |
| 16 KB CE-161 / 32 KB RAM from `&0000` | `&0000` | `NEW &300` | `CALL &0100` | `CALL &0200` |
| other modules | `PEEK &7863` * 256 | RAM start + `&300` | + `&100` | + `&200` |

## Using

1. PRO mode: `NEW0`, `NEW &nnnn` from the table (if you do not know it, load the installer and `RUN` it: it stops with `NEW &nnnn IN PRO!`; give that `NEW &nnnn` and load the installer again).
2. Enter (or `CLOAD` the tape `SL1500`) the installer, `RUN`. ENTER for RX on PB2 (`0` for PB0). It shows INSTALLING..., then `SL1500 READY 4800 PB2` (or PB0), the two calls and `AFTER NEW0: NEW &nnnn`.
   Then `NEW`: the routines stay (a plain `NEW` keeps the start of the BASIC).
3. **Saving programs to Windows PC**: `CALL` SAVE (RUN mode). 
4. **Load programs from Windows PC**: `NEW`, `CALL` LOAD, then Send in SerComet within 30 s (**BREAK** ends the waiting at once).


## Version 2: routines of the ROM, BREAK, sums (280 bytes instead of 312)

The code (`asm/uart1500_sl.asm`) now uses a few routines of the system ROM, which are byte for byte the same in the ROM revisions A01, A03 and A04
(compared with the ROM listings `PC-1500-A0x.asm`, see `tools/verify_sl1500.py`). They are never called inside a bit loop, so the timing of 4800 bps is not touched:

| ROM | used for |
|---|---|
| `VEJ (CC) dd` (DDC8) | `X := (&78dd)`: the start of the program (`&7865`), 2 bytes instead of 8 |
| `VEJ (CA) dd` (C001) | `(&78dd) := X`: the end pointer (`&7867`) and the edit start (`&7869`, as NEW sets it), 2 bytes instead of 8 |
| `SJP &D09C` (DEL_DIM_VAR_1) | when the received program has reached the **dimensioned variables** (`DIM`), they are deleted as the ROM does after entering a line (before, `VAR_START` stayed inside the program) |
| `VMJ (A6)` (CHK_BRK, E451) | **BREAK**: the flag of the BREAK key (LH5811, `&F00B` bit 1) is polled once in 256 loops while LOAD waits; it also ends a 0.5 s wait in the middle of a file |

* **BREAK** (LOAD only): nothing received yet: X = 3 and the program is untouched; in a pause of a file: X = 2 and the memory is empty (as after any error). The flag is cleared at the start and at the end of LOAD.
  While the characters follow one another directly the BREAK key is not polled (the pauses are too short); it works while LOAD waits for the file and in pauses longer than about 7 ms.
  **The BREAK flag with the interrupts disabled (`RIE`) was tested in the simulator only, not on a real PC-1500.**
* **Sums:** LOAD adds every received byte into a sum kept on the stack (no register is free in the receive loop) and checks `sum = 2 * checksum byte` at the end,
  instead of a second pass over the program (about 0.3 s less for 6 KB). SAVE sums the bytes while it sends them (no first pass over the program of about 0.4 s); the checksum byte replaces the end marker
  `FFH` only for the time of the transmission, as before. The file is the same as before.
* The ROM routines were run as machine code in the simulator (`tools/verify_sl1500.py`: BREAK while waiting, in a pause, stale flag; `DIM` variables deleted or kept; edit start; with `PC1500_ROM_DIR=<folder with a01 a03 a04>` it also compares the ROM bytes with the listings).
  Not tried on a real PC-1500 yet.
* `KT` (stop bit of SAVE) is 19 instead of 26: the end test and the sum are executed between two characters now, a character takes 10.15 bit times as before. All the other timing constants are unchanged.

## Archive

`archive/` keeps earlier versions: `sl1500_v1.txt` / `sl1500_v1.wav` (installer with LOAD at RAM start + `&C5`, SAVE at + `&184`), `sl1500_ml_pb2.*`, `sl1500_ml_pb0.*`
(the 312 bytes of LOAD + SAVE as a machine-language file, with tape recordings, for loading with `CALL &BCE8` / `&BD3C`; **not working yet**, the header handling was not finished)
and `sl1500_ce161.txt`: an installer that put the code at the top of the 16 KB module (LOAD `&3E00`, SAVE `&3F00`, with a guard in LOAD that stops at `&3E00`; kept for the case
that the protection switch of the CE-161 is used). The measured facts about it: with the switch on the module cannot be written (then the BASIC must start in the internal RAM: `NEW0`, `NEW &4000`);
`MEM` after `NEW0` is 22330 with a CE-161.
