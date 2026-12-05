# Saver/Loader for the Sharp PC-1600 (V5.0, 9600 bps, programs of any length)

LOAD and SAVE of BASIC programs through the software UART (8N1, **fixed 9600 bps**; TX = PC7 pin 29, RX = PB2 pin 27 of the 15-pin connector CN9, TTL levels), for SerComet (target PC-1600, Software Serial).
The loader uses the PC-1600's own ROM routines, so programs **of any length across all the memory banks** (RAM modules in M mode, CE-1600M) are saved and loaded.
The code lives in the block of the module 3 (`&EC00`-`&EFFF`, 1 KB taken from the BASIC memory) and **survives `NEW`, `NEW0` and power off**. OLD and NEW ROM revisions are recognized by the installer.
**Status: tested in a Z-80 emulator with the real ROM images; the tests on the machine are in progress** (see `TESTS_modules.md`, T17).

![PC-1600 connected to the FTDI cable and SerComet](../../img/pc1600_uart_connection.png)

| File | Contents |
|---|---|
| `Basic/sl_v5.0.txt` | the BASIC installer V5.0 (send it with SerComet in the RS-232 text mode, or type it) |
| `asm/uart1600_sl5.asm` | the source (Z-80, `z80asm`), 475 bytes |
| `tools/build_sl5.py` | builds the installer from the source |
| `tools/verify_sl5.py` | emulator test with the ROM images (`pip install z80`; the images are not in the repository) |
| `tools/sl5_host.py` | a small command line host (send / receive with the line pause) for tests without SerComet |
| `ROM_analysis_SL.md`, `TESTS_modules.md` | how the ROM routines are used; the test procedures (T16 chain walker `Basic/tst_chain.bas`, T17 the SL) |

## Using

1. `NEW0` (empty memory: the installer allocates the block and moves the BASIC areas), send `Basic/sl_v5.0.txt` and `RUN`. It checks the ROM, allocates `&EC00`-`&EFFF` and shows
   `SAVE: ADR &EC00` and `LOAD: ADR &ED00` (`X=1 OK 2 ERR 3 NIL 4 FULL`). `UNKNOWN ROM` = another ROM revision: nothing is changed. After that `NEW` and `NEW0` are allowed: the code stays.
2. SerComet: target **Sharp PC-1600**, **Software Serial** (9600 bps and the pause after every program line are fixed), open the port.
3. **Save** (PC-1600 to PC): `X=0 : CALL &EC00,X` (RUN mode, direct command). SerComet receives the file by itself (`X` = 1 when done).
4. **Load** (PC to PC-1600): `NEW`, `X=0 : CALL &ED00,X`, then **Send** in SerComet within 30 s. `X`: 1 = loaded, 2 = format or checksum error, 3 = nothing received, 4 = does not fit; after 2 or 4 the program area is left empty.
   The PC-1600 finishes 0.5 s after the last byte. SerComet sends the program line by line with a pause of 3 ms after every line (the ROM stores the line meanwhile; 40 KB takes about 8 s more).

The file is the program lines as they are in the memory (tokens) and one checksum byte (the sum of all bytes modulo 256).

## Older versions

V4.0 (1200 to 19200 bps, code behind the installer text, programs up to about 12 KB; `Basic/sl_v4.0.txt`, `asm/uart1600_sl.asm`, `tools/build_sl.py`, `tools/verify_sl.py`) and V3.2 / V2.1 are kept as working fallbacks.
The V4.0 installer can be loaded from tape (below).

## Installing the loader from tape

The installer is a BASIC program; it puts the machine-language LOAD and SAVE into the RAM. It can be loaded in two ways:

- **With a CE-1600P or CE-152 (MODE 0, PC-1600 tape format):** play `wav/sl1600_mode0_CE-1600P.wav` and `LOAD "CAS:SL1600"`.
- **With only a CE-150 (MODE 1, PC-1500 tape format): confirmed to work.** Switch the PC-1600 to **MODE 1**, play `wav/sl1600_mode1_CE-150.wav` into the CE-150 and `CLOAD` the program,
  then **switch back to MODE 0** and `RUN` it. The program stays in the memory when the mode is changed, so the installer runs normally in MODE 0 (the machine code it installs is for the Z-80 of MODE 0).
  This way the Saver/Loader can be installed **without a CE-1600P**, with the CE-150 of the PC-1500 alone.

Then `RUN` asks for the speed (ENTER = 9600), shows INSTALLING and ends with the two calls.

Use: install with `RUN` (the installer ends and its lines disappear: the code stays in the memory). Save: `CALL &xxxx` (the SAVE address shown, direct command). Load: `NEW`, `CALL &xxxx` (the LOAD address shown), then Send in SerComet within 30 s.
**Where the code lives (V4.0):** it is put behind the installer text (start of the program + 3072 bytes) and the start of the BASIC program is moved behind it (both pointer notations, `FE3CH` and `F865H`). `NEW` keeps this start (tested on the machine), so a program of any size up to the end of the memory (`MEM`) can be loaded without overwriting the code. It costs about 3.6 KB of the BASIC memory (the installer text plus the two routines).
V3.2 had the code at `&C100` and could not load a program that goes through that area (more than about 10 KB from an extension module starting at `98C5H`).
With a variable (`X=0 : CALL &C100,X`): 1 = loaded, 2 = checksum error, 3 = nothing received, 4 = does not fit.
More details (memory layout of the BASIC, pointers, timing) in the comments of `asm/uart1600_sl.asm` and in the
[UART1600 repository](https://github.com/Ante1000/sharp_pc-1600_software_uart).
