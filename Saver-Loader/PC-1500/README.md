# Saver/Loader for the Sharp PC-1500 and PC-1500A,<br>working together with SerComet transfer tool

Fast and convenient LOAD and SAVE of BASIC programs on the Sharp PC-1500(A) through the software UART, instead of a cassette recorder or the audio in/out of a PC.
The routines work directly in the program memory. This saver/loader works with the SerComet transfer software (also in this repository).<br>
The code survives `NEW`, `NEW0`, and Reset (but not full-Reset or battery removal).

## How to use

1. Load the installer: tape recording `wav/sl1500_pc1500a.wav` (**for PC-1500A**) or `wav/sl1500_pc1500.wav` (**for PC-1500 with a RAM module**) with `CLOAD`, or type in `Basic/sl1500_pc1500a.txt` / `Basic/sl1500_pc1500.txt`.
   - **PC-1500A (bare or with a RAM module):** `NEW0`, load the installer, `RUN`. The code goes to the machine language RAM.<br>
No `NEW &nnnn` is needed. 
   - **PC-1500 with a RAM module:** in PRO mode `NEW0`, then `NEW &nnnn` (see the table), load the installer, `RUN`. <br>
   The code goes to the program RAM, so **after every `NEW0` the command `NEW &nnnn` is needed again**. The installer prints the values for your machine.<br>

 | Configuration | `NEW` after `NEW0` | LOAD | SAVE |
 |---|---|---|---|
 | bare PC-1500 | noth enough RAM to run the installet 
 or with other RAM modules  | `NEW &300` | `CALL &0100` | `CALL &0200` |
 | PC-1500 with CE-161 16 KB RAM 
 or with other RAM modules  | `NEW &300` | `CALL &0100` | `CALL &0200` |
  | bare PC-1500  `NEW &300` | `CALL &0100` | `CALL &0200` |
 | PC-1500A with CE-161 16 KB RAM 
 or with other RAM modules  | `NEW &300` | `CALL &0100` | `CALL &0200` |
   LOAD: `CALL &7C10`, SAVE: `CALL &7D00`. <br>
 | CE-161 16 KB / 32 KB RAM from `&0000` | `NEW &300` | `CALL &0100` | `CALL &0200` |
 | other modules (RAM start = `PEEK &7863` * 256) | RAM start + `&300` | RAM start + `&100` | RAM start + `&200` |

3. `RUN` the installer, answer the RX port (ENTER = PB2, `0` = PB0). It shows the CALL addresses for SAVE (PC-1500(A) to Windows PC) and LOAD (Windows PC to the pocket computer).
4. Switch the Sharp off and connect the 60-pin connector to an FTDI adapter (it makes a COM port in Windows, visible in SerComet) as in the picture. A direct connection or a 1 mm double-row pin header can be used.
5. In SerComet select the PC-1500 target and the COM port. The transfer uses fixed settings (4800 bps, 8N1).
   - **Save** (Sharp to PC): `CALL&nnnn`(address according to the above table), then SerComet automatically receives the file.
   - **Load** (PC to Sharp): `NEW`,then `CALL&nnnn`(address according to the above table), then Send in SerComet within 30 s. The BREAK key ends the waiting.

![PC-1500A connected to the FTDI cable and SerComet](../../img/connection1_pc1500_ftdi_sercomet.png)

## Further details

**PC-1500A.** It has 1 KB of RAM for machine language programs at `&7C00`-`&7FFF` (the PC-1500 without A has only a mirror of `&7800`-`&7BFF` there).
Measured on a real PC-1500A (bare machine and with a CE-161): it is a separate RAM, not a mirror (`&7FFF` is not `&7BFF`); `&7C00` itself cannot be
written (it always reads 13), `&7C01` upwards can; the check sum of `&7C01`-`&7FFF` did not change after errors, a program with GOSUB, RESERVE keys,
CSAVE / CLOAD, LPRINT (CE-150), `NEW0`, `NEW &n`, switching off and on, nor after fitting and removing a working CE-161. The BASIC variables grow downwards
from the top of the RAM (`&7899/9A`, `&5800` after `NEW0`), so the top of the program RAM is not a safe place; this area is outside of the BASIC memory.
The installer checks that `&7FFF` is a RAM of its own (on a PC-1500 without A it stops with `NO ML RAM AT &7C00`),
POKEs 280 bytes and reads every byte back (`ML RAM WRITE ERROR`). The code is lost with `ALL RESET` or when the batteries are out (keep the tape). The memory for BASIC programs is not reduced.

**Result code.** With a variable, `X=0 : CALL &7D00,X` (SAVE) gives X = 1 when done; `X=0 : CALL &7C10,X` (LOAD) gives 1 = loaded, 2 = checksum error,
3 = nothing received (or BREAK), 4 = does not fit; after 2 or 4 the memory is left empty. (For a PC-1500 with a module use the addresses of the table.)

**PC-1500 with a RAM module** (CE-151 4 KB, CE-155 / CE-159 8 KB, CE-161 / CE-163 16 KB or 32 KB). The installer reads the start and the top of the RAM (`PEEK &7863`, `PEEK &7864`) and stops with `NEED RAM MODULE`
when the RAM is smaller than 4 KB. **LOAD is at RAM start + `&100`, SAVE at + `&200`, the BASIC from + `&300`.** `NEW0` puts the start of the BASIC to RAM start + `&C5`, where the first lines
would overwrite the code, hence the `NEW &nnnn` (and not the `NEW 256` of the CE-161 manual). `NEW0`, `NEW 256` and `NEW &n` only write the end marker `FFH` and change the pointers (measured on a CE-161).
The BASIC variables are allocated from the top of the RAM downwards, the code is below the BASIC program, so neither can reach it. The code is lost by `NEW0` followed by a program (without `NEW &nnnn`),
by `NEW 256`, by a faulty `POKE` and when the batteries are out.

**Version 2 (280 bytes, was 312).** The code uses a few routines of the system ROM, byte for byte the same in A01, A03 and A04, never inside a bit loop (the 4800 bps timing is unchanged):
`VEJ (CC)` / `VEJ (CA)` read and write the program pointers (also the "edit start" `&7869`, as `NEW` does), `DEL_DIM_VAR_1` (`&D09C`) deletes `DIM` variables when the loaded program reaches them,
`VMJ (A6)` polls the BREAK key (flag `&F00B` bit 1) while LOAD waits. BREAK with nothing received gives X = 3 and leaves the program untouched; in a pause inside a file it gives X = 2 and an empty memory.
While the characters follow one another directly the key is not polled, only while LOAD waits for the file and in pauses longer than about 7 ms. The checksums are summed while sending / receiving (no second pass over the program).
The file format is unchanged.

## Files

| File | Contents |
|---|---|
| `Basic/sl1500_pc1500a.txt`, `wav/sl1500_pc1500a.wav` | installer for the **PC-1500A** (code in the machine language RAM). Tape name `SL1500A` |
| `Basic/sl1500_pc1500.txt`, `wav/sl1500_pc1500.wav` | installer for the **PC-1500** with a RAM module (nothing to choose, the RAM is read from the machine). Tape name `SL1500` |
| `asm/uart1500_sl.asm` | the source (LH5801) of LOAD and SAVE |
| `tools/lh5801asm.py`, `tools/build_sl1500.py` | a small LH5801 assembler and the installer builder (`python3 tools/build_sl1500.py pc1500` / `pc1500a`) |
| `tools/pc1500_bas2wav.py` | BASIC text to a tape recording (WAV) for `CLOAD`: `python3 tools/pc1500_bas2wav.py Basic/sl1500_pc1500a.txt wav/sl1500_pc1500a.wav SL1500A` (44.1 kHz, 8 bit, 8 s leader tone, about 2.5 minutes) |
| `tools/verify_sl1500.py` | simulator test of SAVE, LOAD, BREAK, the ROM routines and the installers (about 90 s, Python 3 only); with `PC1500_ROM_DIR=<folder with a01 a03 a04>` it also compares the ROM bytes with the listings |

## Archive

`archive/` keeps earlier versions: `sl1500_v1.txt` / `sl1500_v1.wav` (LOAD at RAM start + `&C5`, SAVE at + `&184`), `sl1500_ml_pb2.*`, `sl1500_ml_pb0.*`
(LOAD + SAVE as a machine-language file with tape recordings, for `CALL &BCE8` / `&BD3C`; **not working yet**, the header handling was not finished)
and `sl1500_ce161.txt`: an installer that puts the code at the top of the 16 KB module (LOAD `&3E00`, SAVE `&3F00`, with a guard in LOAD that stops at `&3E00`; for the case that the protection switch of the CE-161 is used).
With the switch on the module cannot be written (then the BASIC must start in the internal RAM: `NEW0`, `NEW &4000`); `MEM` after `NEW0` is 22330 with a CE-161.
