# PC-1600: tests for a resident loader and for programs larger than 12 KB

Purpose: decide (1) where the Saver/Loader code can live so that `NEW` / `NEW0` do not erase it (main RAM, or a RAM module such as the CE-1600M)
and (2) how a program larger than the 12 KB of the main memory is stored in the chain of memory banks. Background: `DESIGN_big_programs.md`.
Send the results back as typed numbers or a photo of the display. **Nothing here is proven yet; the tests are the proof.**

## Rules of the tests (learned on the machine)
* **A direct command is one statement** (no colon). Everything else is a **program with line numbers**. All prompts of the programs are keys (no ENTER, no INPUT:
  statements after an `INPUT` on the same line were skipped).
* No `FOR` loop over a hex address (error 19): loops count from 0 and add the address. Lines are at most 78 characters.
* A program stays in the memory when the machine is switched off; `NEW`, `NEW0` and `NEW "S0:",&n` erase it.
* **Switch the PC-1600 off before inserting or removing a module.** Use empty modules only. Note which modules are inserted in every result!
* Do the tests in the order T1 ... T5; **T6 only after the others** (if the PC-1600 does not start well after it: switch off, take the module out; `ALL RESET` erases the memory).
* Window 8000H-BFFFH: bank 0 = slot 1 first half, 1 = slot 1 second half, 2 = slot 2 first half, 3 = slot 2 second half [manual 3.12.1, I/O port 31H].
  CE-1600M (64 KB) only in slot 2, only 32 KB visible at once; CE-161 16 KB; the 32 KB module: slot 1 = banks 0+1, slot 2 = banks 2+3.

## Already known (first results, with a 32 KB off-brand module inserted by mistake)
* `C000`-`C0C4` held 197 x FFH (sum 50235) and did not change after switching off and on or after filling the ML reserve.
* The bytes written to `C100`-`C1FF` survived power off, `NEW0`, `NEW`, `NEW "S0:",&800` and `NEW "S0:",&1000`: **NEW0 does not clear the RAM.**
* A typed program of 1.1 KB did **not** overwrite them: with an extension module a program is stored in the module first (the chain: extension banks, then the main memory).
* The bare PC-1600: `MEM` = 11352.

## Files (`Basic/`)
| File | Use |
|---|---|
| `tst_c0.bas` | T1: key 1 fills `C000`-`C0C4` with 1..197 (sum 19503), key 2 prints the sum |
| `tst_ptr.bas` | T2/T10: `MEM`, the pointers / module tables, the reserve boundary; the rows go to `COM1:` (`O = 1`) |
| `tst_map.bas` | T12a: runs of equal bytes in `E000`-`FFFF` to COM1: |
| `tst_alloc.bas` | T13: allocates a block with `CALL 02DF` (EXROM 3), fills it with a pattern and reports the table `F02E`-`F055` and the damage (COM1:) |
| `tst_seg3.bas` | T15: only the segment 3 (D = 1024): keys A/F/C/I/R/S, results on the display, R = report to COM1: |
| `tst_seg.bas` | T14: allocates the segments 1, 2, 3 (256 bytes each) with `CALL 02DF`, keys A/F/C/I, results on the display |
| `tst_hole.bas` | T12b: pattern fill / check of a region (`EE00`-`EFFF`), `DIM` filling of the memory |
| `tst_mark.bas` | T10/T11b: writes `5A` at `C0C5` and `A5` at the last byte of the reserve (`C000+n-1`); run right after `NEW "S0:",&n` |
| `tst_bx_install.bas` | puts the helper **BX** (112 bytes, source `asm/bx.asm`) at `&C200`; BX reads or writes bytes of the window 8000H-BFFFH of any bank through the ROM routines BANKREAD / BANKSET and restores the old bank |
| `tst_hd.bas` | T3, T5: 8 bytes at `8000` (H) and at `BFF8` (T) of the banks 0-3 |
| `tst_bxd.bas` | any part of a bank (change B, A, N in line 20) |
| `testlong_26k_dump.bas` | T11b: a 26 KB self-checking program with the dump block (`RUN 9200`), goes into the main RAM when the module has a big reserve |
| `testlong_15k_dump.bas` | T4: the self-checking long program with a dump block (`RUN 9500`); it prints `SIZE` only (no expected value: the size of the block is not predictable) |
| `tst_hd.bas` | T5: heads of the banks 0-3, then MEM |
| `tst_stub.bas` | T5a: a 5-byte stub in `C000` calls the module code by BANKCALL2 |
| `tst_t6.bas` | T6: writes a test system software module into a bank, calls it, shows a counter |

BX parameters: `&C100` bank 0-7, `&C101/&C102` address low/high (8000H-BFFFH), `&C103` count 1-200, `&C104` 0 = read, 1 = write, buffer `&C110`-`&C1D7`,
result `&C105`: 0 ok, 1 bank error, 2 wrong address / count (nothing done). Tested in a Z-80 interpreter with stubs of the two ROM routines, **not on the PC-1600**.

## T1: is `C000`-`C0C4` free for our code? (bare PC-1600, no module)
`NEW0`, type `tst_c0.bas`, `RUN`, key 1: `SUM = 19503`. Switch off, on, `RUN`, key 2: the sum must be 19503 again.
Then the check command (one statement) after `NEW0` and again after `NEW`: `PRINT PEEK &C000;PEEK &C062;PEEK &C0C4` expected `1 99 197`
(the area is not cleared by NEW0 / NEW and is not used by BASIC).

## T2: pointers, module tables, MEM
Type `tst_ptr.bas` once after `NEW0`. For every configuration: switch off, change the modules, switch on, `RUN`. If the program is lost, type it again.
C0 no module (done: `MEM` 11352); C1 CE-1600M in slot 2; C2 CE-161 in slot 1; C3 the 32 KB module in slot 1; C5 CE-161 in slot 1 and CE-1600M in slot 2.
Write down every line (`MEM`, `F016:`, `F02A:`, `F1C3:`, `F1D6:`, `F865:`, `F8A6:`, `FE2A:`, `FE3C:`, `C0C5:`).

## T3: what is in the banks (headers, which banks exist)
`NEW0`, `NEW "S0:",&1000`, type `tst_bx_install.bas`, `RUN` (BX INSTALLED AT &C200), `NEW "S0:",&1000` (BX stays), type `tst_hd.bas`.
For each configuration C1, C2, C3, C5: switch off, change, on, `RUN` (8 lines, a key after the fourth). A bank without memory shows FF or repeated rubbish.
The first 8 bytes of every bank that exists are the module header; it decides the type of the module [manual 3.13.2].

## Results so far (bare PC-1600, CE-161 slot 1, 32 KB slot 1, CE-1600M slot 2) and what they mean
* T1: `C000`-`C0C4` keeps its content through switching off and `NEW0`: **free for a stub of up to 197 bytes.** The old T1b (the `C100` reserve) is not needed:
  `NEW0` does not clear the RAM, and the reserve of `NEW "S0:",&n` is the established way (I2C driver).
* T2: after inserting a module `NEW0` is needed. `MEM` grows by 16384 (CE-161), 32768 (32 KB), only **10240 (CE-1600M)**. The program then starts at `80C5` (CE-161, 32 KB: bank start + C5)
  or `98C5` (CE-1600M), i.e. **the first 197 bytes of the first extension bank are reserved like `C000`-`C0C4`**. Logical bank at `FE3E`: 05 (main memory, CE-161), 04 (32 KB, CE-161 + CE-1600M).
  ADTBL (`F1D6`-): CE-161 `.. .. .. .. 01`, 32 KB `.. .. .. 01 11`, CE-1600M `.. .. A2 32 32`.
* T3: a bank without memory reads `B0` (the last byte fetched: the open bus); the CE-161 appears in banks 0 and 1 (mirrored); the CE-1600M in banks 2 and 3 (FF at the head and the tail).
* T4: the ROM loads the 16 KB program through the chain without errors (the size 16020 instead of 16068 is the error of my size calculation: it counts HEX$, RIGHT$, INKEY$ ... by letters).
  Open: `ERROR IN BLOCK 105` in the dump run, and the dump of the banks was not reported (repeat T4, see below).
* T6: the header and the code written into the CE-161 by BX work: **`CALL &8008` from BASIC runs the code in the module** (COUNTER = 1).

## More results (T4, T5a, T5b) and what they mean
* **The display shows 16 characters per line:** the dump programs now print rows of at most 16 characters (`F016 FF FF FF FF`, 4 bytes per row). The first versions lost the last bytes of every row
  (so the bytes 5-8 of the module headers are still unknown).
* T4 (32 KB module alone, ROM load): `ERRORS: 0`, `SIZE 16106`: the ROM loads the 16 KB program through the chain without errors. The `ERROR IN BLOCK 105` lines were **my bug**: the key wait of the dump block
  jumped to line 170 of the test (a copied line number), which ran the test again with wrong variables. Fixed (the dump block is at line 9200 now).
* T5a: **a module with the system software header is still counted as extension memory** (`MEM` +16384 after `NEW0`), its header survives `NEW0`, `CALL &8008` works, but **the PC-1600 did not start
  after the module was run at power-on** (the module code is entered at power-on and our `RET` is wrong: the start protocol is unknown). **Do not use the system software header.**
  (A module that still has it: switch off, take it out, `INIT` it in another state.)
* T5b: `INIT` needs an empty program memory (otherwise error 103: `NEW "S0:",&1000` first). Headers: 32 KB `"P"` `55 00 00 C5 8?`, `"F"` `55 80 25 00 0?`; CE-1600M `"P"` `55 00 00 C5 8?`, `"F"` `55 80 E2 00 0?`;
  CE-161 `"P"` `81 00 01 00 0?`, `"M"`/`"F"` `FF FF ..`; `MEM` does not count a module in `"P"` / `"F"`. The CE-1600M after `INIT "S2:","M"` gives the full 32 KB (MEM 44312; the 10 KB
  before was a leftover partition); bank 3 of it holds `5A 32 2B F0 ..` that `INIT` does not touch; below `98C5` there is old program text.
* So the resident loader will not be a system software module. The new plan: the image on a **RAM disk (`"F"` module)** and loaded by a ROM command (`BLOAD`) after `NEW0` (T8).

## T4 again (32 KB module alone in slot 1; CE-1600M alone in slot 2 afterwards)
Load the **new** `testlong_15k_dump.bas` from tape (the old one has the bug). `NEW0`, `PRINT MEM`, `NEW "S0:",&1000`, BX installed (`PRINT PEEK &C200` = 245), load, `RUN`: write down `ERRORS` and `SIZE`.
Then `RUN 9200` (a key after every 4 rows): `MEM`, the pointers `F016`, `F02A`, `F1C3`, `F1D6`, `F865`, `F8A6`, `FE2A`, `FE3C`; then for every bank of the table `F1D6`-`F1DA`: `BANK n`, 8 bytes at `80C0`, 8 at `98C0`,
the last 16 at `BFF0`. Write down all rows. (To save the 10 minutes of the tape: after the first load do `SAVE "S2:LONG"` when a RAM disk exists, T8.)

## T8: a RAM disk and BLOAD (the resident installer on a card; syntax: check the manual)
`NEW "S0:",&1000`, `INIT "S1:","F"` (32 KB module in slot 1; or `"S2:"` for the CE-1600M). Then, from the manual: `SAVE "S1:HD"` / `LOAD "S1:HD"` / `FILES "S1:"` for a BASIC program
(type `tst_hd.bas`, `SAVE`, `NEW0`, `LOAD`, `RUN`) and `BSAVE` / `BLOAD` for the BX bytes: with BX installed `BSAVE "S1:BX",&C200,&C26F`, then `NEW0`, `PRINT PEEK &C200` (not 245 only if overwritten),
`POKE &C200,0`, `BLOAD "S1:BX"`, `PRINT PEEK &C200` = 245. Write down the exact syntax that works and whether the files survive `NEW0` and switching off.
If it works, all test programs can live on the card (`LOAD` instead of typing) and the loader image too.

## T9 (small): full headers
With `tst_hd.bas` after `INIT "Sn:","P"` and `"F"` (32 KB in slot 1, CE-1600M in slot 2): the 8 bytes of H0 / H2 (two rows of 4).

## The plan now: SL in the ML reserve (`NEW "S0:",&n`), calls `CALL &C100` (LOAD) and `CALL &C200` (SAVE)
Facts: `C0C5`... keeps its content through `NEW0`, switching off and inserting a module [test]. `NEW "S0:",&n` reserves `n` bytes at the start of **every** memory piece of the chain
(manual 2.2: `NEW "S0:",&1000` gives `S0 bank 3 8000-8FFF` and `S0 bank 0 C0C5-CFFF`); with a module the program started at `9000` (bank start + n) [test].
So the SL lives at `C100`/`C200` in the main RAM reserve; the main RAM is the **last** piece of the chain and is used only by a program that does not fit in the modules.
After `NEW0` give `NEW "S0:",&n` once (n = `&600` is enough for both routines) - on a bare machine a program typed after a plain `NEW0` would overwrite the reserve.
What is not known yet (tests T10, T11): that the program starts exactly after the reserve in the main RAM and never touches it, and how the chain continues in the main RAM
(start address, logical bank number, end pointers). The loader of programs above 12 KB needs this.

## How the test programs report (COM1:, 1200 baud, LPRINT)
`tst_ptr.bas` and `testlong_26k_dump.bas` (block `RUN 9200`) set the port themselves (lines 30-40 / 9220-9230) and write every row with `LPRINT`:
`SETCOM "COM1:",1200,8,N,1,N,N` / `INIT "COM1:",512` / `SETDEV "COM1:",KI,PO`. No keys, no direct commands (`O = 0` in line 20 / 9210 = the display instead).
You only need: SerComet (Jeff) in the PC-1600 RS-232 mode, 1200 baud, 8N1, no flow control, Terminal window open; copy its whole text to me.
`tst_mark.bas` (5 lines) does the two marker POKEs itself: it reads the start of the program (`FE3C`), takes `n`, writes `5A` at `C0C5` and `A5` at `C000+n-1` (the last byte of the reserve).
The programs also print the rows around the start of the program and around `C000+n` automatically.

## Address rule of `NEW "S0:",&n` (the result of the first T10)
The first bare T10 gave `FE3C = C190`: `C190 = C000 + &190`, so the reserve had been given in **decimal** (`NEW "S0:",400` is `&190`). The rule is: **start = C000 + n** (n in hex with `&`),
the reserve is `C0C5` ... `C000 + n - 1`, the program starts at `C000 + n`. Always type the `&`.

## T10: the top of the reserve, bare PC-1600 (no module; nothing in the slots)
1. `NEW0`, `NEW "S0:",&400` (with `&`!).
2. Type `tst_mark.bas` (5 lines), `RUN`: it prints `C0C5 = 5A` and `C3FF = A5`. Then `NEW "S0:",&400` again (the reserve and the markers stay; the program is removed).
3. Type `tst_ptr.bas` (about 27 lines; it overwrites nothing of the reserve), `RUN`. Send the Terminal text.
Expected: `FE3C` row `00 C4 ..`; row `C0C5` starts with `5A`; the row at `C3FC` ends with `A5` (the last byte of the reserve) and the row `C400` is the program (`00 0A ..`).
4. Type 20 more lines with new numbers (any), `RUN` again: the markers must stay and the program must still start at `C400`.

## Results of T10 / T11 (first runs) and what they show
* T10 with the CE-1600M in slot 2 (not bare): the markers `5A` at `C0C5` and `A5` at `C4C4` stayed, `C4C5` and above stayed `FF`: **with a module the main RAM is not used at all.**
  The program started at `8C00` in the bank 2 (logical 04); the table `F016`-`F022` had `S2MTb = S2MBb = 03` and `ADTBL+3 = A2`: **the CE-1600M still carried a program-module (P) area from the T5b / T9 tests**
  (the header was not removed by `INIT "S2:","M"`). Use a clean module for the tests (a module that was in `"P"`: `INIT "S2:","F"` and then `"M"`, then check `F016`-`F022` are `FF`).
* T11 with the 32 KB module alone (M, `NEW "S0:",&400`): `ERRORS 0`, `SIZE 16254`. Start `8400` in the bank 0 (logical 04) = **bank start + n**; end `837E` in the bank 1 (logical 05);
  `F865`-`F868` = `04 00 03 7E` (the addresses with the top bit inverted). 15360 (`8400`-`BFFF`) + 894 (`8000`-`837E`) = 16254 = `SIZE`: the program continues in the next bank at `8000`, **no reserve in the second bank**.
  The program was not big enough to enter the main RAM (the module has 32 KB). The markers stayed.
* Not clear: the tail of the bank 0 (`BFF0`...) showed `FF` here, but `51 49 34 43 58 0D 00 00 ..` in T4 (`n = &1000`). `FF` / `00` after the last line are probably the old content of the module (not written by the ROM),
  so the end of a bank cannot be recognised by padding. How the ROM finds the end of a bank (the line chain, the free space) must be seen in a longer dump of the tail (T11b).

## T11b: the spill into the main RAM (the 32 KB module alone as M, a big reserve makes the module too small)
`NEW "S0:",&2000`: the reserve is made in the first bank of the module (`8000`+`&2000` = `A000`) and, according to the manual, also at the start of the main RAM (`C0C5`-`DFFF`);
the module keeps 24576 bytes for the program, the rest of a 26.5 KB program goes into the main RAM. The test shows where the chain continues and that the reserve in the main RAM survives.
1. Only the 32 KB module in slot 1, nothing in slot 2. `NEW "S0:",&1000`, `INIT "S1:","M"`, `NEW0`, `PRINT MEM` (about 44100).
2. `NEW "S0:",&2000`. Type `tst_mark.bas`, `RUN` (it prints `C0C5 = 5A` and `DFFF = A5`).
3. `NEW "S0:",&2000`. Type `tst_bx_install.bas`, `RUN` (`BX INSTALLED AT &C200`). `NEW "S0:",&2000` again.
4. Load `testlong_26k_dump.bas` from the tape (about 6 minutes), `RUN`: it prints `ERRORS` and `SIZE` on the display. (If the program does not fit, `MEM` / an error tells it: use `&1800` in all `NEW "S0:"` above, and the markers again.)
5. `RUN 9200`: the rows come to COM1: (SerComet Terminal open, 1200 baud). It sends: `MEM`; the pointers; the row `C0C5`; the rows around the start of the program (`9FFC`...`A003`) and around `E000` (`DFFC`...`E003`);
   the last 8 bytes before the program end; then for each bank `BANK n`, 8 bytes at `8000`, 32 bytes at `BFE0` (needs BX).
Expected: `ERRORS: 0`; row `C0C5` starts with `5A`; the row `DFFC` ends with `A5`; the program continues in the main RAM (the row `E000` = program bytes, if the program is long enough);
`FE3F`/`FE40`/`FE41` show the end in the main RAM and its logical bank. Send the Terminal text as it is.

## Results of T10 (bare) and T11a (32 KB module alone, `NEW "S0:",&2000`)
* T10 bare, `&400`: `MEM` 9377, `FE3C` = `00 C4`, markers `5A` at `C0C5` and `A5` at `C3FF` stay, program starts at `C400`; with 20 more lines the same. **The reserve at `C0C5`-`C000+n-1` works on the bare machine.**
* T11a, module 32 KB, `&2000`: `ERRORS 0`, `SIZE 26447`, start `A000` (`FE3C` = `00 A0`, bank `04`) = bank start + n, end `C74F` in the main RAM. `F1D6`-`F1DA` = `00 00 00 01 11` (two module banks).
  **The program continues in the main RAM from `C000` (not from `C000+n`): `C0C5` holds program bytes (`F1 B1 36 3A`), `SIZE` = 24576 + `&74F` (1871 = `C74F - C000`). Marker `DFFF` untouched.**
  So **with a module the reserve of `NEW "S0:",&n` exists only in the first module bank; the main RAM piece is used from `C000` when the module is full** and everything in `C000`-`C0C4`, `C100`, `C200` is overwritten
  by a program that spills over (as BX and the SL would be).
* The error 19 in 9390 of the first 26k dump: the check line / line numbers above 9999; the dump block is renumbered (routines 9600/9700/9800, all below 9999) and when BX is not installed the bank dump is skipped (`NO BX`).
  Install BX **after** loading the big program is impossible (it needs `NEW "S0:"` first), so for the bank dump run T4 style (`tst_bxd.bas`) on a smaller program.

## T12: a safe place for the SL in the internal RAM (against NEW0, a long program and a module M with a long program)
Known: `C000`-`C0C4` survives `NEW0` but a program that spills from a full module into the main RAM starts at `C000` and overwrites it (T11a); the reserve `C0C5`-`C000+n-1` exists only on the bare machine.
The user memory of the bare machine ends at about `EDFF` (`C52A` + `MEM` 10197 = `EDFF`), the work area of the system starts at `F000`: **`EE00`-`EFFF` was the candidate (rejected, see the results below; `ED00`-`EDFE` is the next one)** (above the user memory, below the work area).
It must be shown that nothing of the system writes there (buffers, the COM1: buffer of `INIT "COM1:",512`, variables, the stack, files, `SAVE` / `LOAD`, errors) and that arrays (`DIM`) stay below it.
Commands: `NEW0` deletes the program and resets all pointers (the RAM is not erased); `NEW "S0:",&n` deletes the program and makes the reserve of `n` bytes (always with `&`); plain `NEW` is not used.
Every result goes to COM1: (SerComet in the PC-1600 RS-232 mode, 1200 baud, 8N1, Terminal open); copy the Terminal text. `tst_hole.bas` also shows `DAMAGED n` on the display.

**T12a - the map**
* Bare: switch off, take the modules out of both slots, switch on. `NEW0`. Type `tst_map.bas` (20 lines). `RUN` (1-2 minutes). Send the Terminal text (ends with `DONE`).
* With the module: switch off, the 32 KB module in slot 1 (slot 2 empty), on. `NEW "S0:",&1000`, `INIT "S1:","M"`, `NEW0`, `PRINT MEM` (about 44090: the module is in). Type `tst_map.bas`, `RUN`, send the text.

**T12b - the pattern test, bare machine** (modules out). `NEW0`, type `tst_hole.bas` (31 lines). `RUN`, key **F** (the display: `FILLED`; the program ends). Scenario by scenario (re-fill with `RUN`, **F** before each one;
write down the result of each: `DAMAGED 0` or the ranges + count):
1. `RUN`, **C** (the check starts the COM1: port itself: `SETCOM`, `INIT`, `SETDEV`).
2. `RUN`, **F**; switch off and on (the program should still be there, otherwise type it again); `RUN`, **C**.
3. `RUN`, **F**; `NEW0`; type the program again; `RUN`, **C**.
4. `NEW0`, type the program, `RUN`, **F**; `NEW "S0:",&400`; type the program again (it starts at `C400`); `RUN`, **C**; then `NEW0`.
5. Type the program, `RUN`, **F**; `RUN`, **D**: the program makes an array `DIM Q(N)` of about all the free memory (the display shows `MEM` left, then the check). If the machine says a memory error, the array is too big: in line 150 change `8` to `9`, `10`, `12` ... until it fits;
   if `MEM` left is large (over 1000), take a smaller divisor. Write down `MEM` and the result. Then `NEW0`.
6. (optional, if you have the SerComet text mode ready) `RUN`, **F**; `SETCOM "COM1:",1200,8,N,1,X,N`, `INIT "COM1:",512`, `LOAD "COM1:"` with the SerComet sending `tst_hole.bas` as text; `RUN`, **C**.

**T12b - with the 32 KB module in slot 1** (as in T12a: `NEW "S0:",&1000`, `INIT "S1:","M"`, `NEW0`, `PRINT MEM` about 44090):
M1. Type `tst_hole.bas`, `RUN`, **F**; `NEW0`; type the program again; `RUN`, **C**.
M2. `RUN`, **F**; `NEW "S0:",&2000`; type the program again; `RUN`, **C**; then `NEW0`.
M3. Type the program, `RUN`, **F**; `RUN`, **D** (the array fills the 44 KB; it may take a while); write down `MEM` and the result; `NEW0`.
M4. (the long program, the spill into the main RAM) `NEW "S0:",&2000`, type `tst_hole.bas`, `RUN`, **F**, then `NEW "S0:",&2000` again (the program is gone, the reserve and the pattern stay);
   load `testlong_26k_dump.bas` from the tape (about 6 minutes), `RUN` (`ERRORS 0`, `SIZE`), `RUN 9200`: the last row of the Terminal text is `EE00-EFFF DAMAGED n`.
Send all results with the scenario number. If one scenario damages the region, the ranges tell what writes there (a buffer, the array, the COM1: port); then the region in line 20 can be moved (T12a shows the other holes).
If the area stays intact in all of them the SL (about 400 bytes) goes to `ED00`-`EDFE`; after a power failure it must only be installed again.

## Results of T12 and what they show
* Map (bare and with the 32 KB module alike): the user memory ends at **ECFF** (`C2B2` + `MEM` 10829 = `ECFF`; I had added `EDFF` before: wrong). `E000`-`ECF0` = `FF` (free user memory, never written).
  **`ED00`-`EDFE` = `FF` in both maps, also after the tests below: nothing wrote there (255 bytes, just above the user memory).** `EDFF` and `EE00`-`EFFF` hold system data (no runs).
* Pattern test in `EE00`-`EFFF`: intact after `RUN` with the COM1: init (1), off/on (2); **damaged 510 of 512 bytes by `NEW0` + typing (3) and by `NEW "S0:",&400` + typing (4), also with the module (M1, M2)**: NEW0 / NEW rewrite the region.
  So `EE00`-`EFFF` is NOT usable. The `DIM` scenarios (5, M3: damaged 0) did not fill the memory (`MEM` stayed 10661 / 43428): inconclusive. M4 (26 KB program) result was cut off, and the region is rewritten by the `NEW "S0:"` before the load anyway.
* With the module in S1: zeros at `E588`-`ECFF` in the third map (variables / arrays are probably allocated at the top of the user memory, going down from `ECFF`).
* Next: T13 = the same pattern test for `ED00`-`EDFE` (the default of `tst_hole.bas` and of the `RUN 9200` block). 255 bytes hold one routine (SAVE 176 B or LOAD 213 B), not both: a second hole is needed (`F8C0`-`F93F` zeros, `FD00`-`FDF6` zeros etc.; the system may use zero areas, so test one by one: crash risk).

## What the Systemhandbuch (D. von Oheimb, pages 1-54) says about the RAM below `F000`
* `CALL 02DF` (DE = size in bytes, C = module number) gives a ROM module its **own work RAM**: C = `00` standard system memory, `01`-`07` ROM bank 1-7 (start 4000), `08`-`0E` the same for start 6000,
  `0F` the COM buffer (like `INIT "COM:",size`), `10` the file buffers (like `MAXFILES=n`, DE = n * 313). The allocated start is in `(F02E + 2*C)`, the end is `(F02E + 2*C - 2) - 1`.
  Example in the book: disk buffer of 0428H bytes: `(F038)` = `EBD7`, `(F036)` = `F000` (so the areas are allocated **downwards from `F000`**, and the BASIC user memory ends below the lowest one).
* So `EE00`-`EFFF` and (very probably) `ED00`-`EDFF` are such buffers (COM buffer 512, file buffers 313 each): they are rewritten by `NEW0`, `INIT "COM1:"`, `MAXFILES`. **`ED00`-`EDFE` is therefore NOT safe**: it is `FF` only because the buffer has not been used yet.
* The table `F02E`-`F04F` (and `F050`-`F05B`: S1/S2 flags, `F0AE`/`F0AF` the ROM bits) shows who owns what: `tst_map.bas` and `tst_ptr.bas` now print `F02E`-`F055` and `F0AE`-`F0B0`.
* Idea: allocate our own block with `CALL 02DF` (a free module number, DE = 400H): the system lowers the user memory top and protects the block. Open: does it survive `NEW0`, `INIT "COM1:"`, `MAXFILES`, a reset? The table decides.
* Also from the book: the editor uses `FD00`-`FDFF`, the keyboard FIFO is `F0DF`-`F11E`, the BASIC print buffer starts at `FBB0`. The appendix E7 (system RAM map) and chapter C1 (program memory and variables) are not in the 54 pages given.

## Free RAM according to the Systemhandbuch (appendix 7, system RAM map) - is there a fixed free block of 400 bytes?
No. The free or only conditionally used places of `C000`-`FFFF`:
* `FD00`-`FDFF` (256 B, only the Japanese version uses it; the map `FD00`-`FDF6` = 0) + `FCD8`-`FCFF` (40 B, unnamed) = **296 contiguous bytes `FCD8`-`FDFF`**; `FE7E`-`FEFF` (130 B, "unused"; the book's own boot program puts code at `FEE0`-`FEF8`),
  `FF40`-`FFFF` (192 B; the book's hex monitor uses `FF6E`-`FFD9`), `FF00`-`FF3F` (WAKE$(0), WAKE$(1) strings). `FE7E`-`FFFF` = 386 B, but with the WAKE$ strings and the monitor's table.
* Not free: `F500`-`F5FE` Z80 stack (the editor sets SP to `F5FF`), `F21D`-`F31C` the input buffer, `F3C7`-`F4FF` default FCB, `F650`-`F6FF`, `F750`-`F7FF`, `F8C0`-`F9CF` the standard variables (the zero runs of the map: E$-O$, P$-Z$, A$-D$, A-Z),
  `FA00`-`FB5F` registers, stack, string buffer, `FB60`-`FBFF` cassette and tokenizer buffers, `FC00`-`FCAF` the file work area, `F800`-`FB4F` "LH-5083 stack" (MODE 1).
* `C008`-`C0C4` is the RESERVE memory (strings I-III, function keys), `C0C5` the start of BASIC (`NEW "S0:",&n` moves it up; the book's own boot program does `NEW "S0:",&839` and loads the Hexmon with `BLOAD ...,#0,&C0C5`: **the intended place for machine code**).
* `ED00`-`EFFF` are the buffers allocated with `CALL 02DF` (COM buffer C=0F, file buffers C=10): not free.
* **The legal way to get a block of any size: `CALL 02DD` (EXROM3WK, "for own application": DE = bytes, module no. 3) / `CALL 02DF` (C = module number)**: the system takes the bytes below the other buffers, lowers the user-memory top and records start / end in
  the table `F02E`-`F04F` (start of module C = `(F02E+2C)`, end+1 = `(F02E+2C-2)`; the lower addresses are the higher numbers). The BASIC variables beyond A-Z, A$-Z$ live just below the module areas and grow down towards the program (`F899`, `F864`).
  The 400-byte SL would sit there, in every configuration, also with the card (the main RAM is not touched by a program that lives in the module; a spill would stop at the user-memory top).
**T13 - does the allocated block survive?** (bare machine first) `tst_alloc.bas` (40 lines, only the standard variables, so nothing sits above the block):
1. `NEW0`, `NEW "S0:",&400` (C100 is the scratch for the 8-byte call). Type `tst_alloc.bas`. `SETCOM "COM1:",1200,8,N,1,N,N` is done by the program (key R).
2. `RUN`, key **R**: the baseline report (table `F02E`-`F055`, `MEM`; the block does not exist yet, `BLOCK` start = end).
3. `RUN`, key **A**: `ALLOC DONE` (512 bytes, module 3: line 20 `D`, `C`). `RUN`, **R**: `MEM` must drop by about 512; the table entry `F034` (and below) changed; `BLOCK xxxx-yyyy` has 512 bytes.
4. `RUN`, **F** (fills the block with a pattern, `FILLED`), `RUN`, **R**: `DAMAGED 0`.
5. After every step: `RUN`, **R** (first re-fill with `RUN`, **F** only when a step damaged the block): (a) switch off and on; (b) `MAXFILES=3` (direct command), then `MAXFILES=2`; (c) `INIT "COM1:",1024`, then `INIT "COM1:",512`;
   (d) `NEW0`, type the program again; (e) `NEW "S0:",&400` and type it again. Write down `MEM`, the `BLOCK` range, the table and `DAMAGED` of each.
6. With the 32 KB module as M (T12a procedure): the same A, F, then `NEW "S0:",&2000`, load `testlong_26k_dump.bas`, `RUN 9200`: the last row `DMG n (the label is short: the display shows 16 characters)` (or `NO BLOCK`).
Dangerous: do not press **F** before **A** (the block would not exist and the pattern would go to the table address). If the machine hangs, switch off; a reset would lose the RAM disk.

## Results of T13 (bare machine): the block allocated with `CALL 02DF`, C = 3, D = 512
* Before: `MEM` 9580, table `F02E`...: all areas `F000` / `EFFF`, `F04E` (file buffers, C=10) = `EDFF`. After `A` (`CALL &C100`: `LD DE,0200`, `LD C,03`, `JP 02DF`): `MEM` 9068 (-512), block `EE00`-`EFFF`
  (`F034` = `EE00`, `F032` = `F000`), the other areas moved down by 512 (`F036` = `EE00`, `F038`... = `EDFF`, `F04E` = `EBFF`): **the new block is always the top one: start = `F000` - D** (as long as no module with a smaller number than 3 has memory).
* Pattern after `F`: `DAMAGED 0`, and it stayed 0 after: `MAXFILES=3` (`MEM` 8556, `F04E` = `E98D`: only the file buffers moved), `INIT "COM1:"`, `NEW0` + typing (`MEM` 9383), `NEW "S0:",&400` + typing (`MEM` 8556). **The block is NOT touched by NEW0, NEW "S0:", MAXFILES, INIT COM1:.**
* The test with the 32 KB module (step 6) was done with the OLD `testlong_26k_dump.bas` (the last row `EE00-EFFF DAMAGE...` is the old label; the file of the commit `8de6f74` prints `DMG n (the label is short: the display shows 16 characters)`), so it is to be repeated: A and F first (with the module and `NEW "S0:",&2000`), then load the new file and `RUN 9200`.
* The block `EE00`-`EFFF`: SAVE at `EE00`, LOAD at `EF00` is possible with D = 512; the installer must be run only on an empty program memory with only the standard variables (the allocation moves the areas below), and after a total reset it must be done again (the check: `F032`-`F035` give `end+1` and `start`; code present: a checksum).

## T14 - the final test of the segments 1, 2, 3 (`tst_seg.bas`, 82 lines)
One program, keys: **A** allocates three segments of `D` = 256 bytes each (`CALL 02DF` with C = 1, 2, 3; the 22-byte call code is poked to `FD80`, the unused Japan-mode area, so no `NEW "S0:"` is needed), **F** fills them with an address pattern (`FILLING` / `FILLED`),
**C** checks them (`CHECKING`, then `S1 EF00 DMG 0` = start address of the segment and the number of damaged bytes, `CHECKED`), **I** shows `MEM` and the three address ranges, **S** = **A** + **F** + **C** in one key (the allocation is skipped when the three segments already exist), **R** sends a full report to COM1: (1200 baud, as before: the table `F02E`-`F055`, `MEM`, the ranges, `DMG` and the first damaged address of each segment; it sets `SETDEV "COM1:",KI,PO`, so do not use R with the printer connected). Every screen is cleared first, has at most 4 lines and waits for a key at the end (so nothing scrolls away). After a total reset only **A** (once) and **F** are needed again.
Expected layout after **A**: S1 `EF00`-`EFFF`, S2 `EE00`-`EEFF`, S3 `ED00`-`EDFF` (S1 is the top one; `MEM` drops by 768). The program uses only the standard variables (A-Z, A$-Z$) so that the allocation has nothing to move.
Procedure: `NEW0` (and the modules as you want), type or send `tst_seg.bas`, `RUN`, **I** (all `NONE`), `RUN`, **A**, `RUN`, **I** (the three ranges), `RUN`, **F**, `RUN`, **C** (expected `DMG 0` x3).
Then the events, one by one; after each: `RUN`, **C** (write down the three numbers; if a segment is damaged, `RUN`, **F** again before the next event; a program lost by `NEW0` is typed / sent again first):
off/on; `NEW`; `NEW0`; `NEW "S0:",&400`; `MAXFILES=1`, `MAXFILES=5`; `INIT "COM1:",1024`; `SETCOM`, `LPRINT` / `SAVE "COM1:"`; the CE-1600P (printer) connected and `LPRINT` to it, then disconnected; the floppy CE-1600F, if you have it; the card
(CE-161, the 32 KB module) put in / taken out (power off) and `INIT "S1:","M"` / `"F"`; `BSAVE` / `BLOAD`, `FILES`; a long program (the 26 KB test) loaded; the RESET button (not the total reset). The segment with the fewest `DMG` wins (the SL goes to the most robust one; if S1 and S2 survive, the loader can take both: 512 bytes).

### T14 first run (what it showed) and the corrected event cycle
* Phase 1 worked: S1 `EF00`-`EFFF`, S2 `EE00`-`EEFF`, S3 `ED00`-`EDFF`, `DMG 0` x3, report intact (`MEM` 41609 with the 32 KB module). Before **A** S3 already existed as `EE00`-`EFFF` (the 512-byte block of T13: it survived several power-offs).
* After the first event: **S1 and S2 `NONE`, S3 `EF00`-`EFFF` (256 B), `DMG 256`**, and the same through all later events (NEW, NEW0, printer, card in / out, "F" mode, SAVE/LOAD, 26 KB and 6 KB programs, step 13). So the table was rebuilt: the segments 1 and 2 (no ROM module with that number) were released,
  S3 (the bank-3 ROM module is present: `F0AE` = `10`) kept its size and moved to the top. But the later `DMG 256` results carry no information: S3 was not filled again after the first damage. **The events after the first one have to be repeated with a fill before each.**
* Corrected cycle for EVERY event (key **S** = allocate when missing + fill + check, one key): `RUN`, **S** (must show `DMG 0` x3), then the event, then `RUN`, **I** (do the three ranges still exist?) and `RUN`, **C**. If the event damages or removes something, note it and start the next event again with `RUN`, **S**.
  Do the events ONE AT A TIME, starting with the power off / on, so that we know which event released the segments 1 and 2.

## T15 - the segment 3 only (`tst_seg3.bas`, 81 lines)
S3 is the only segment that survives power-off with its data (T14: after the power-off the block moves to `F000` - size, the data move with it; S1 and S2 are released). `tst_seg3.bas` tests only `C` = 3 with `D` = 1024 (line 20), the planned size of the SL (`EC00`-`EFFF`).
Keys: **A** allocates (`ALLOCATING`, `ALLOC DONE`, `MEM`), **F** fills (`FILLING`, `FILLED`; the pattern depends on the position in the block, so a moved block stays valid), **C** checks (`CHECKING`, `S3 EC00-EFFF`, `DMG n`), **I** info (`MEM`, `S3` range, `F0AE`/`F0AF` ROM bits,
`F123`/`F125` slot coding: `F` = M, `0` = P, `1` = F, `2` = S in the low nibble), **R** the full report to COM1: (1200 baud, as before: the module tables `F015`-`F02C`, `F02E`-`F055`, `F0AE`, `F123`, `F1D6`, `FE3C`, the range, `DMG`, first damaged address, 16 bytes at the start and at the end of the block;
it sets `SETDEV "COM1:",KI,PO`), **S** = **A** + **F** + **C**. Each screen has at most 4 lines and waits for a key. Only the standard variables are used.
Cycle for every event: `RUN`, **S** (must give `DMG 0`), the event, then `RUN`, **I** and `RUN`, **C**; write down the range and `DMG`. A program lost by `NEW0` is loaded again first.
**Configuration 1 - the bare PC-1600** (no cards): `NEW0`, load the program, then the events: switch off / on; `NEW`; `NEW0`; `NEW "S0:",&400`; the RESET button.
**Configuration 2 - the 32 KB module in slot 1**: power off, insert it, on; `NEW "S0:",&1000`, `INIT "S1:","M"`, `NEW0`, `PRINT MEM` (about 44090), load the program, **S**. Events: off / on; `NEW0`; the card taken out (power off, power on, **I** and **C**) and put in again; `INIT "S1:","F"` (the card becomes a RAM disk) and
back to `"M"` (`NEW "S0:",&1000` first when the INIT says error 103); `SAVE` / `LOAD` / `FILES` on S1:; RESET.
**Configuration 3 - the CE-1600M in slot 2** (alone, then together with the 32 KB module in slot 1): as in 2 with `INIT "S2:","M"`; events: off / on; `NEW0`; taken out and put in; `INIT "S2:","F"` / `"M"`; RESET.
**Configuration 4 (if the printer works)** the CE-1600P connected with the power off, then `LPRINT`; **I**, **C**; then disconnected.
**The long program**: the new `testlong_26k_dump.bas` (the last row `DMG n` now checks S3 by the same pattern): with the 32 KB module, **S** first, then `NEW "S0:",&2000`, load the long program (about 6 minutes), `RUN`, `RUN 9200`; the program is lost by the load of course, so the check is its last row.
Send me for each event: the result of **I** (the S3 range, `MEM`) and of **C** (`DMG`), and the **R** report once per configuration (after the first **S**) and once after the first event that changes the range or damages the block.

## What the results decide
* The loader code can stay in the main RAM through `NEW0` when nothing overwrites it: with an extension module programs go to the module first; without one `C000`-`C0C4` (197 bytes) is the candidate.
* T6 yes: the code lives in the module, a short stub copies it into the main RAM.
* T3 / T4 give the layout of the bank chain; then the loader of programs above 12 KB can be written (a Z-80 routine that fills the banks line by line).
