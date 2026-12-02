# PC-1600: tests for a resident loader and for programs larger than 12 KB

Purpose: decide (1) where the Saver/Loader code can live so that `NEW` / `NEW0` do not erase it (main RAM reserve, or a RAM module such as the CE-1600M)
and (2) how a program larger than the 12 KB of the main memory is stored in the chain of memory banks. Background: `DESIGN_big_programs.md`.
Send the results back as typed numbers or a photo of the display. **Nothing here is proven yet; the tests are the proof.**

## Rules of the tests (learned on the machine)
* **A direct command must be one statement** (no colon). Everything else is a **program with line numbers** (typed, or sent with SerComet / tape).
  A direct command can still have several items: `PRINT PEEK &C100;PEEK &C101`, `POKE &C100,1,2,3`, `CALL &C200`.
* **No FOR loop over a hex address** (`FOR I=&C000 TO ...` gives error 19): the loops count from 0 and add the address: `PEEK (&C000+I)`.
* Lines are at most 78 characters. A program stays in the memory when the machine is switched off, but is erased by `NEW`, `NEW0` and `NEW "S0:",&n`.
* **Switch the PC-1600 off before inserting or removing a module.** Use empty modules only (a test can overwrite their contents).
* Do the tests in the order T1 ... T5; **T6 only after the others** (it writes into a module; if the PC-1600 does not start well, switch off and take the module out;
  `ALL RESET` is the last resort and erases the memory).
* Window 8000H-BFFFH: bank 0 = slot 1 first half, 1 = slot 1 second half, 2 = slot 2 first half, 3 = slot 2 second half [manual 3.12.1, I/O port 31H].
  CE-1600M (64 KB) only in slot 2, only 32 KB visible at once; CE-161 16 KB; the 32 KB module: slot 1 = banks 0+1, slot 2 = banks 2+3.

## Files (`Basic/`)
| File | Use |
|---|---|
| `tst_c0.bas` | T1a: sum of `C000`-`C0C4` |
| `tst_res.bas` | T1b: fills `C100`-`C1FF` with 0..255 |
| `tst_fill.bas` | T1b: 24 comment lines (about 1.1 KB), overwrite the start of a released ML area |
| `tst_ptr.bas` | T2: `MEM` and the pointers / module tables, ENTER after each screen |
| `tst_bx_install.bas` | puts the helper **BX** (112 bytes, source `asm/bx.asm`) at `&C200`; BX reads or writes bytes of the window 8000H-BFFFH of any bank through the ROM routines BANKREAD / BANKSET and restores the old bank |
| `tst_bxd.bas` | T3: dump of a part of a bank (change B, A, N in line 20) |
| `tst_bxw.bas` | T6: writes the test header and code into a bank |
| `testlong_15k_dump.bas` | T4: the self-checking long program (expected size 16043 with the added lines) with a dump block: `RUN 9500` |

BX parameters: `&C100` bank 0-7, `&C101/&C102` address low/high (8000H-BFFFH), `&C103` count 1-200, `&C104` 0 = read, 1 = write, data buffer `&C110`-`&C1D7`,
result `&C105`: 0 ok, 1 bank error, 2 wrong address / count (nothing was done). Tested in a Z-80 interpreter with stubs of the two ROM routines, **not on the PC-1600**.

## T1: does the main RAM survive NEW, NEW0, power off? (PC-1600 alone, no module)
**T1a, `C000`-`C0C4` (197 bytes below the BASIC start), read only.** `NEW0`, type `tst_c0.bas` (7 lines), `RUN`: write down SUM and the two bytes.
Repeat: after switching off and on (the program stays), after typing `tst_fill.bas` as well, after `NEW0` + retyping, after `NEW` + retyping. A changing sum = BASIC uses the area.
**T1b, the machine-language reserve.** `NEW0`, `NEW "S0:",&1000`, type `tst_res.bas`, `RUN` (FILLED). The check command **CHK** (one statement):
`PRINT PEEK &C100;PEEK &C101;PEEK &C17F;PEEK &C1FE;PEEK &C1FF` expected `0 1 127 254 255`.
*Sequence A* (do CHK after every step): at once; off for a minute, on; `NEW`; `NEW0`; `NEW "S0:",&1000`; `NEW "S0:",&800`; `NEW "S0:",&1000`.
*Sequence B:* `NEW0`, `NEW "S0:",&1000`, `tst_res.bas`, `RUN`; `NEW`; type `tst_fill.bas`; CHK (a released reserve is overwritten by a new program).

## T2: pointers, module tables, MEM
Type `tst_ptr.bas` once (17 lines) after `NEW0`. For every configuration: switch off, change the modules, switch on, `RUN` (ENTER after each screen). If the program is lost, type it again.
C0 no module; C1 CE-1600M in slot 2; C2 CE-161 in slot 1; C3 32 KB module in slot 1; C4 32 KB module in slot 2; C5 CE-161 in slot 1 and CE-1600M in slot 2.
Write down every line: `MEM`, `F016:`, `F02A:`, `F1C3:`, `F1D6:`, `F865:`, `F8A6:`, `FE2A:`, `FE3C:`, `C000:`.

## T3: what is in the banks (headers, which banks exist)
`NEW0`, `NEW "S0:",&1000`, type `tst_bx_install.bas` (it has 8 DATA lines), `RUN` (BX INSTALLED AT &C200), `NEW "S0:",&1000` (BX stays), type `tst_bxd.bas`.
For each configuration C1..C5 and B = 0, 1, 2, 3: the head (`A=&8000`, `N=24`) and the tail (`A=&BFE8`, `N=24`): edit line 20, `RUN`. A bank without memory shows FF or repeated rubbish.
Report the first 8 bytes of every bank that exists: that is the module header, it decides the type of the module [manual 3.13.2].

## T4: a long program in the chain (the ROM loads it, we only look)
Configuration C1 (then C5). `NEW0`, `NEW "S0:",&1000`, BX installer, `RUN`, `NEW "S0:",&1000` (BX stays; it sits at the start of the main memory, the chain ends there).
Load `testlong_15k_dump.bas` with the ROM (tape, as you loaded the installer; `LOAD "CAS:..."`). `RUN`: `ERRORS: 0` and `SIZE 16043 EXPECTED 16043`.
Then `RUN 9500`: the pointers (as in T2) and for banks 0-3 the head (15 bytes at `&8000`) and the tail (24 bytes at `&BFE8`). Look for: does a bank start with a line (number hi, lo, length)?
What stands after the last whole line of a bank (FF, 00, rubbish)? Does the next bank start with the next line number? Where does the main memory continue?

## T5: module types
Find in the BASIC manual the commands that make a RAM module a file / program / system software module (probably `INIT "S1:"`-like) and the syntax of `XPEEK` / `XPOKE` / `XCALL`, and send them.
With CE-161 in slot 1 dump its first 16 bytes with `tst_bxd.bas` (B = 0, A = &8000, N = 16): as it is, and after each command that changes its type.

## T6: a system software module (only after T1-T5; CE-161 in slot 1; the module contents are lost)
Header `55 00 08 80 00 00 00 82` and at 8008H the code `21 F0 C1 34 C9` (ld hl,C1F0H / inc (hl) / ret) [header: manual 3.13.3]. BX is installed (T3), the reserve exists.
Type `tst_bxw.bas`, `RUN` (BX RESULT 0), check with `tst_bxd.bas` (B = 0, A = &8000, N = 13). Then direct commands, one by one:
`POKE &C1F0,0` ; `CALL &8008` ; `PRINT PEEK &C1F0` = 1 means the module code can be called on demand.
Switch off, on, `PRINT PEEK &C1F0` = 2 means it also ran at power-on (and the reserve survived).

## What the results decide
* T1 yes (`NEW0` keeps the reserve): the loader stays in the reserve, one `NEW "S0:",&n` after `NEW0` brings it back.
* T1 no, T6 yes: the code lives in the module, a short stub copies it into the main RAM.
* T3 / T4 give the layout of the bank chain: then the loader of programs above 12 KB can be written (a Z-80 routine that fills the banks line by line).
