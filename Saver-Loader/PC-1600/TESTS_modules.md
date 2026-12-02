# PC-1600: tests for a resident loader and for programs larger than 12 KB

Purpose: decide (1) where the Saver/Loader code can live so that `NEW` / `NEW0` do not erase it (main RAM reserve, or a RAM module such as the CE-1600M)
and (2) how a program larger than the 12 KB of the main memory is stored in the chain of memory banks. Background: `DESIGN_big_programs.md`.
Every result is to be sent back as typed numbers or a photo of the display. **Nothing here is proven yet; the tests are the proof.**

## Safety
* **Switch the PC-1600 off before inserting or removing a module.** Use empty modules only (a test can overwrite their contents).
* Do the tests in the order T1, T2, T3, T4, T5; **T6 only after the others** (it writes into a module and can make the machine start badly:
  if the PC-1600 does not start, switch off, take the module out; `ALL RESET` is the last resort and erases the memory).
* "Direct command" = typed in RUN mode without a line number. Programs can be loaded with SerComet (Software UART Saver/Loader) or typed.
* Modules available: CE-1600M (64 KB, **slot 2 only**, only 32 KB visible at once), CE-161 (16 KB), a 32 KB module (slot 1 = banks 0+1, slot 2 = banks 2+3).
  Window 8000H-BFFFH: bank 0 = slot 1 first half, 1 = slot 1 second half, 2 = slot 2 first half, 3 = slot 2 second half [manual 3.12.1, I/O 31H].

## Files
| File | Use |
|---|---|
| `Basic/tst_ptr.bas` | prints `MEM` and the pointers of the BASIC and of the module tables (T2) |
| `Basic/tst_bx_install.bas` | puts the helper **BX** (112 bytes, source `asm/bx.asm`) at `&C200`; BX reads or writes bytes of the window 8000H-BFFFH of any bank through the ROM routines BANKREAD / BANKSET and restores the old bank |
| `Basic/tst_bxd.bas` | dumps a part of a bank with BX (change B, A, N in line 20) |
| `Basic/testlong_15k.bas` | self-checking long program (prints ERRORS and its size, expected 15093) for T4; `tools/make_testprog.py 30000 file` makes a bigger one |

BX parameters: `&C100` bank 0-7, `&C101/&C102` address low/high (8000H-BFFFH), `&C103` count 1-200, `&C104` 0 = read, 1 = write, data buffer `&C110`-`&C1D7`,
result `&C105`: 0 ok, 1 bank error, 2 wrong address / count (nothing was done). Tested in a Z-80 interpreter with stubs of the two ROM routines, **not on the PC-1600**.
Direct read of 6 bytes: `POKE &C100,2,0,&80,6,0 : CALL &C200 : FOR I=0 TO 5 : PRINT RIGHT$ ("0"+HEX$ (PEEK (&C110+I)),2);" "; : NEXT I`

## T1: does the main RAM survive NEW, NEW0, power off? (PC-1600 alone, no module)
**T1a: C000H-C0C4H (197 bytes below the BASIC start), read only.** After `NEW0` type
`S=0:FOR I=&C000 TO &C0C4:S=S+PEEK (I):NEXT I:PRINT S` and write the number down. Repeat it after: typing a 10-line program and `RUN`; `NEW`; switching off and on.
If the number changes, BASIC uses the area and it is not for us.
**T1b: the machine-language reserve.** `NEW0`, `NEW "S0:",&1000`, then fill it: `FOR I=0 TO 255:POKE &C100+I,I:NEXT I`.
Check command (call it CHK): `S=0:FOR I=0 TO 255:S=S+PEEK (&C100+I):NEXT I:PRINT S;PEEK (&C100);PEEK (&C17F);PEEK (&C1FF)`; expected `32640 0 127 255`.
Run CHK after each step and write the answer: (1) at once; (2) after typing and running any 20-line program; (3) `NEW`; (4) `NEW0`; (5) `NEW "S0:",&1000`;
(6) `NEW "S0:",&800`; (7) `NEW "S0:",&1000`; (8) switch off for a minute, on; (9) `NEW0`.

## T2: pointers, module tables, MEM
Load `tst_ptr.bas` after `NEW0` and `RUN` (ENTER after each screen). Do it for every configuration (switch off, change, on, `NEW0`):
C0 no module; C1 CE-1600M in slot 2; C2 CE-161 in slot 1; C3 32 KB module in slot 1; C4 32 KB module in slot 2; C5 CE-161 in slot 1 and CE-1600M in slot 2.
Write down every line (`MEM`, `F016:`, `F02A:`, `F1C3:`, `F1D6:`, `F865:`, `F8A6:`, `FE2A:`, `FE3C:`, `C000:`).

## T3: what is in the banks (headers, which banks exist)
`NEW0`, `NEW "S0:",&1000`, run `tst_bx_install.bas` (it says `BX INSTALLED`), `NEW "S0:",&1000` again (BX stays), load `tst_bxd.bas`.
For each configuration C1..C5 dump with B = 0, 1, 2, 3: the head (`A=&8000`, `N=24`) and the tail (`A=&BFE8`, `N=24`). A bank without memory shows FF or repeated rubbish.
Report the first 8 bytes of every bank that exists: they are the module header (the type of the module is decided by it [manual 3.13.2]).

## T4: a long program in the chain (the ROM loads it, we only look)
Configuration C1 (then C5). `NEW0`, load `testlong_15k.bas` with the ROM (tape, as you loaded the installer; `LOAD "CAS:..."`), `RUN`: it must print `ERRORS: 0` and
`SIZE 15093 EXPECTED 15093`. Then **without** loading anything else, as direct commands: the pointer lines of T2 by hand, e.g.
`FOR A=&F865 TO &F868:PRINT HEX$ (PEEK (A));" ";:NEXT A`, same for `&FE2A-&FE2C`, `&FE3C-&FE45`, `&F1D6-&F1DA`, `&F02A`, `&F8A6-&F8AB`.
Then with BX (it survives the `LOAD`): for every bank listed in `F1D6-F1DA` (bits 4-5 = physical bank) the head (12 bytes at `&8000`) and the tail (24 bytes at `&BFE8`).
Look for: does a bank start with a line (number hi, lo, length)? What is after the last whole line of a bank (FF, 00, rubbish)? Does the next bank start with the next line number?
Which line is the last one in the main memory?

## T5: module types
Find in the BASIC manual the commands that make a RAM module a file / program / system software module (probably `INIT "S1:"`-like) and the syntax of
`XPEEK` / `XPOKE` / `XCALL`, and send them. With CE-161 in slot 1 dump its first 16 bytes with BX (B = 0, A = &8000): as it is, and after each command that changes its type.

## T6: a system software module (only after T1-T5, module CE-161 in slot 1)
Header `55 00 08 80 00 00 00 82` and at 8008H the code `21 F0 C1 34 C9` (ld hl,C1F0H / inc (hl) / ret) [header: manual 3.13.3].
`NEW "S0:",&1000`, run `tst_bx_install.bas`, `NEW "S0:",&1000`, then
`POKE &C1F0,0` and `POKE &C110,&55,0,8,&80,0,0,0,&82,&21,&F0,&C1,&34,&C9` and `POKE &C100,0,0,&80,13,1 : CALL &C200 : PRINT PEEK (&C105)` (0 = ok), read it back with BX.
(a) `CALL &8008 : PRINT PEEK (&C1F0)`: 1 = the module code can be called on demand. (b) Switch off, on, `PRINT PEEK (&C1F0)`: 1 = it ran at power-on (and the reserve survived).

## What the results decide
* T1 yes (NEW0 keeps the reserve): the loader stays in the reserve, a one-line `NEW "S0:",&n` after `NEW0` brings it back.
* T1 no, T6 yes: the code lives in the module, a short stub copies it to the main RAM.
* T3 / T4 give the layout of the bank chain: the loader of programs above 12 KB can be written (a Z-80 routine that fills the banks line by line).
