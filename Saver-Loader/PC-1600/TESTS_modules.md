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
| `tst_ptr.bas` | T2: `MEM` and the pointers / module tables, a key after each screen |
| `tst_bx_install.bas` | puts the helper **BX** (112 bytes, source `asm/bx.asm`) at `&C200`; BX reads or writes bytes of the window 8000H-BFFFH of any bank through the ROM routines BANKREAD / BANKSET and restores the old bank |
| `tst_hdr.bas` | T3, T5: 8 bytes at `8000` (H) and at `BFF8` (T) of the banks 0-3 |
| `tst_bxd.bas` | any part of a bank (change B, A, N in line 20) |
| `testlong_15k_dump.bas` | T4: the self-checking long program (expected size 16068) with a dump block: `RUN 9500` |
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
`NEW0`, `NEW "S0:",&1000`, type `tst_bx_install.bas`, `RUN` (BX INSTALLED AT &C200), `NEW "S0:",&1000` (BX stays), type `tst_hdr.bas`.
For each configuration C1, C2, C3, C5: switch off, change, on, `RUN` (8 lines, a key after the fourth). A bank without memory shows FF or repeated rubbish.
The first 8 bytes of every bank that exists are the module header; it decides the type of the module [manual 3.13.2].

## T4: a long program in the chain (the ROM loads it, we only look)
Configuration C1 (then C5). `NEW0`, `NEW "S0:",&1000`, BX installer, `RUN`, `NEW "S0:",&1000`. Load `testlong_15k_dump.bas` with the ROM (tape, as you loaded the installer).
`RUN`: `ERRORS: 0` and `SIZE 16068 EXPECTED 16068`. Then `RUN 9500`: the pointers and, for banks 0-3, the head (15 bytes at `&8000`) and the tail (24 bytes at `&BFE8`).
Look for: does a bank start with a line (number hi, lo, length)? What stands after the last whole line of a bank (FF, 00, rubbish)? Does the next bank start with the next line number?

## T5: module types
Find in the BASIC manual the commands that make a RAM module a file / program / system software module (probably `INIT "S1:"`-like) and the syntax of `XPEEK` / `XPOKE` / `XCALL`, and send them.
With CE-161 in slot 1 run `tst_hdr.bas` as it is, and after each command that changes its type.

## T6: a system software module (only after T1-T5; CE-161 in slot 1; the module contents are lost)
BX installed (T3). Type `tst_t6.bas`. `RUN`, key 0 (slot 1), key 1 (write): `BX RESULT = 0`. `RUN` `tst_hdr.bas`: `H0 55 00 08 80 00 00 00 82`.
`RUN` `tst_t6.bas`, key 0, key 2: `COUNTER = 1` means the module code can be called on demand. Switch off, on, `RUN`, key 0, key 3: `COUNTER = 2` means it also ran at power-on.

## What the results decide
* The loader code can stay in the main RAM through `NEW0` when nothing overwrites it: with an extension module programs go to the module first; without one `C000`-`C0C4` (197 bytes) is the candidate.
* T6 yes: the code lives in the module, a short stub copies it into the main RAM.
* T3 / T4 give the layout of the bank chain; then the loader of programs above 12 KB can be written (a Z-80 routine that fills the banks line by line).
