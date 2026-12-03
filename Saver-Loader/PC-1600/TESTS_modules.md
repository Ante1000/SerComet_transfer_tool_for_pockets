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
`NEW0`, `NEW "S0:",&1000`, type `tst_bx_install.bas`, `RUN` (BX INSTALLED AT &C200), `NEW "S0:",&1000` (BX stays), type `tst_hdr.bas`.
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

## T4 again (config C1 or the CE-161 alone): the dump of the chain
`NEW0`, `NEW "S0:",&1000`, BX, `NEW "S0:",&1000`, load `testlong_15k_dump.bas` by tape. `RUN`: write down **exactly** all lines (ERRORS, SIZE and any `ERROR IN BLOCK`).
Then `RUN 9500` (a key after every screen): `MEM`; the pointers `F016`, `F02A`, `F1C3`, `F1D6`, `F865`, `F8A6`, `FE2A`, `FE3C`; then for **each bank of the table `F1D6`-`F1DA`** (bits 4-5 of every
entry, a repeated bank only once) three dumps: 10 bytes at `80C0` and at `98C0` (where the program starts in the first bank: `80C5` or `98C5`) and the last 15 bytes at `BFE8`.
Write down all screens. If `ERROR IN BLOCK` appears only after `RUN 9500`, tell when (after which screen).

## T5: does a system software module survive, and what do INIT modes do? (`INIT "S1:","M"|"P"|"F"`)
**T5a, the module of T6 (CE-161 in slot 1 with the header and the code), direct commands one by one:**
1. `PRINT MEM`, then `NEW0`, then `PRINT MEM`: if `MEM` stays at the bare value (about 11339) BASIC ignores the module (good); if it keeps the +16384 BASIC still uses it as extension memory.
2. `NEW "S0:",&1000`, type `tst_t6.bas`, `RUN`, key 0, key 2: `COUNTER = 1` (still callable after `NEW0`).
3. Switch off for a minute, on, `RUN`, key 0, key 3: `COUNTER = 1` = no run at power-on; `COUNTER = 2` = the module ran at power-on.
4. Type and `RUN` `tst_stub.bas`: `COUNTER = 1 (1 = STUB OK)`: a stub in `C000` reaches the module whatever bank the window shows.
**T5b, the INIT modes (BX installed, `tst_hd.bas` typed; the INIT erases the module):** for CE-161 in slot 1 do `INIT "S1:","M"`, `NEW0`, `NEW "S0:",&1000`, type `tst_hd.bas`, `RUN`
(4 lines H0..H3, a key, then MEM); then the same with `"P"` and `"F"` (the 32 KB module in slot 1: `"P"` and `"F"`; CE-1600M in slot 2: `"M"`, `"P"`, `"F"`, banks 2 and 3).
Write down H0..H3 and MEM for every run. For the CE-1600M also `tst_bxd.bas` with B = 2, A = &98C0, N = 16 after `INIT "S2:","M"` (what is below `98C5`?).

## T6 (done: write, call). Step list of the first version
BX installed. `tst_t6.bas`: `RUN`, key 0 (slot 1), key 1 (write): `BX RESULT = 0`; `tst_hdr.bas` / `tst_hd.bas`: `H0 55 00 08 80 00 00 00 82`;
`RUN`, key 0, key 2: `COUNTER = 1`. Switch off, on, `RUN`, key 0, key 3: `COUNTER = 2` would mean it ran at power-on (see T5a).

## What the results decide
* The loader code can stay in the main RAM through `NEW0` when nothing overwrites it: with an extension module programs go to the module first; without one `C000`-`C0C4` (197 bytes) is the candidate.
* T6 yes: the code lives in the module, a short stub copies it into the main RAM.
* T3 / T4 give the layout of the bank chain; then the loader of programs above 12 KB can be written (a Z-80 routine that fills the banks line by line).
