# Saver/Loader for the Sharp PC-1600,<br>working together with SerComet transfer tool

Fast and convenient LOAD and SAVE of BASIC programs on the Sharp PC-1600 through the software UART (8N1, **fixed 9600 bps**), instead of a cassette recorder or a CE-1600P.
It works with the SerComet transfer software (also in this repository): target **PC-1600**, **Software Serial**.<br>
The loader uses the PC-1600's own ROM routines, so programs **of any length across all the memory banks** (RAM modules in M mode, CE-1600M) are saved and loaded.
The code lives in the block of the module 3 (`&EC00`-`&EFFF`, 1 KB taken from the BASIC memory) and **survives `NEW`, `NEW0` and power off**.
OLD and NEW ROM revisions are recognized by the installer. **Status: tested on real machines, working OK.**

## How to use

1. Load the installer (an empty memory is needed, the installer allocates the block and moves the BASIC areas):
   - **From SerComet:** `NEW0`, send `Basic/sl_v5.0.txt` in the RS-232 text mode (or type it in).
   - **From tape:** see "Installing the loader from tape" below.
2. `RUN` the installer. It checks the ROM, allocates `&EC00`-`&EFFF` and shows the addresses:

| Function | Address | Result `X` |
|---|---|---|
| SAVE (PC-1600 to PC) | `CALL &EC00` | 1 = done |
| LOAD (PC to PC-1600) | `CALL &ED00` | 1 = loaded, 2 = format or checksum error, 3 = nothing received, 4 = does not fit |

   `UNKNOWN ROM` means another ROM revision: nothing is changed. After the installation `NEW` and `NEW0` are allowed, the code stays.
3. Switch the Sharp off and connect the 15-pin connector CN9 (TTL levels: TX = PC7 pin 29, RX = PB2 pin 27) to an FTDI adapter (it makes a COM port in Windows, visible in SerComet) as in the picture.
4. In SerComet select the PC-1600 target, **Software Serial** and the COM port (9600 bps and the pause after every program line are fixed), open the port.
   - **Save** (Sharp to PC): `X=0 : CALL &EC00,X` (RUN mode, direct command), then SerComet receives the file by itself.
   - **Load** (PC to Sharp): `NEW`, `X=0 : CALL &ED00,X`, then Send in SerComet within 30 s. After 2 or 4 the program area is left empty.

![PC-1600 connected to the FTDI cable and SerComet](../../img/pc1600_uart_connection.png)

## Installing the loader from tape

The installer is a BASIC program; it puts the machine-language LOAD and SAVE into the RAM. It can be loaded in two ways:

- **With a CE-1600P or CE-152 (MODE 0, PC-1600 tape format):** play `wav/sl1600_mode0_CE-1600P.wav` and `LOAD "CAS:SL1600"`.
- **With only a CE-150 (MODE 1, PC-1500 tape format): confirmed to work.** Switch the PC-1600 to **MODE 1**, play `wav/sl1600_mode1_CE-150.wav` into the CE-150 and `CLOAD` the program,
  then **switch back to MODE 0** and `RUN` it. The program stays in the memory when the mode is changed, so the installer runs normally in MODE 0 (the machine code it installs is for the Z-80 of MODE 0).
  This way the Saver/Loader can be installed **without a CE-1600P**, with the CE-150 of the PC-1500 alone.

## Further details

**File format.** The program lines as they are in the memory (tokens) and one checksum byte (the sum of all bytes modulo 256). The PC-1600 finishes 0.5 s after the last byte.
SerComet sends the program line by line with a pause of 3 ms after every line (the ROM stores the line meanwhile; 40 KB takes about 8 s more).

**Where the code lives (V4.0 and newer).** It is put behind the installer text and the start of the BASIC program is moved behind it (both pointer notations, `FE3CH` and `F865H`).
`NEW` keeps this start (tested on the machine), so a program of any size up to the end of the memory (`MEM`) can be loaded without overwriting the code.
It costs about 3.6 KB of the BASIC memory in V4.0 (the installer text plus the two routines). V3.2 had the code at `&C100` and could not load a program that goes through that area
(more than about 10 KB from an extension module starting at `98C5H`).

More details (memory layout of the BASIC, pointers, timing) in the comments of `asm/uart1600_sl5.asm`, in `ROM_analysis_SL.md` and in the
[UART1600 repository](https://github.com/Ante1000/sharp_pc-1600_software_uart).

## Files

| File | Contents |
|---|---|
| `Basic/sl_v5.0.txt` | the BASIC installer V5.0 (older versions: `sl_v2.1.txt`, `sl_v3.2.txt`, `sl_v4.0.txt`) |
| `wav/sl1600_mode0_CE-1600P.wav`, `wav/sl1600_mode1_CE-150.wav` | tape recordings of the installer (MODE 0 and MODE 1) |
| `asm/uart1600_sl5.asm` | the source (Z-80, `z80asm`), 475 bytes (older: `uart1600_sl*.asm`) |
| `tools/build_sl5.py` | builds the installer from the source |
| `tools/verify_sl5.py` | emulator test with the ROM images (`pip install z80`; the images are not in the repository) |
| `tools/sl5_host.py` | a small command line host (send / receive with the line pause) for tests without SerComet |
| `ROM_analysis_SL.md`, `DESIGN_big_programs.md` | how the ROM routines are used; the design for programs of any length |
| `TESTS_modules.md`, `Basic/tst_*.bas` | the test procedures (T16 chain walker `Basic/tst_chain.bas`, T17 the SL) |
