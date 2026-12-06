![SerComet: a pocket computer talking to a PC](img/imag1.jpg)

# <img src="img/sercomet_icon.png" alt="" width="40" align="top"> SerComet - FILE TRANSFER TOOL AND MUCH MORE!

**Serial file transfer program for pocket computers.** A small Windows program that sends and receives BASIC programs
between a PC and a pocket computer through a serial port (a USB-UART or USB-RS232 adapter). It also features a built-in BASIC tokenizer / detokenizer,
a program editor, a BASIC checker and repair tool, a renumber utility, a compare tool, a terminal and a log. It can also convert BASIC files to audio files (WAV)
for transferring programs to pocket computers through their tape (audio) connectors.<br>
For the Sharp PC-1500 and PC-1600 it provides a simple and reliable way of transferring files through a software serial port (instead of the tape).

Free for personal, non-commercial and educational use ([PolyForm Noncommercial License 1.0.0](LICENSE.md)).

<a href="https://www.buymeacoffee.com/Alex_F4VTS"><img src="img/buymeacoffe58x58.jpg" width="58" alt="Buy me a coffee" title="Buy me a coffee" align="left"></a>
If SerComet saves you time and you like it, click please the picture to buy the author a coffee.
<br clear="left">

## What it does

- **Send and receive BASIC programs with just one click** through a UART (serial) cable with many models of pocket computers (Sharp, Casio, Canon, TRS-80 / NEC and others).
- **Software serial port for the Sharp PC-1500(A) and PC-1600**: a fast and convenient way of transferring files. No hardware modification is needed; you only load a machine-language program into a special part of the memory, which then communicates with the PC in the UART standard. This tiny program survives NEW0 and reset!
- **View, Edit, Delete, Rename, Check Basic, Repair, Renumber, Remove REM, Convert**: practical functions for handling BASIC programs.
- **Check Basic**: a basic check of a listing for a chosen machine (line numbers, repeated numbers, GOTO / GOSUB targets, characters, line length, quotation marks and parentheses, keywords, FOR / NEXT, the program size against the free memory of the computer ...). The rules follow the chosen machine model.
- **Edit / Repair**: a small editor for BASIC text with a **Repair** for the rules of the chosen machine: empty lines, bad REM lines, incorrect colons (after the line number, doubled, at the end of a line), characters that are not allowed, lines without a number, too long lines, lowercase letters in commands, sorting and repeated line numbers.
- **Generate WAV**: for the traditional transfer through the tape input / output, SerComet can generate WAV audio files, and it can also import WAV recordings and convert them to BASIC files.

## Computers

| Target | How |
|---|---|
| Sharp PC-1500 | Software serial port (Software UART, 4800 baud), or RS-232 text through the CE-158(X) |
| Sharp PC-1600 | Software serial port (Software UART, 1200 to 19200 baud), or its RS-232 port |
| Other Sharp | Pocket computers with the 15-pin connector (PC-1350, PC-1360, PC-1450..75, PC-E500 ...): TTL-UART text transfer |
| Casio FX-850P / FX-870P / FX-880P | TTL-UART text transfer, 300 to 4800 baud |
| Canon X07 | TTL-UART with INVERTED logic, 300 to 4800 baud; needs an inverting converter (FTDI with inverted logic set with FT_Prog, or the Arduino bridge in `Arduino_X07_bridge/`) |
| TRS-80 Model 100 / NEC PC-8201 | Simple and reliable with an RS-232 cable or converter, 300 to 19200 baud |
| UART Other | Any computer with a TTL-UART or RS-232 interface |

## What is in this repository

| Folder | Contents |
|---|---|
| [`SerComet/`](SerComet) | The Windows program: C# WinForms source (.NET Framework 4.7.2): `Form1.cs`, `Form1.Designer.cs`, `Program.cs`, `SerComet.ico` |
| [`Saver-Loader/PC-1500/`](Saver-Loader/PC-1500) | **Software Serial port (UART) = Saver/Loader for the PC-1500(A)**: LOAD and SAVE of BASIC programs through the software UART, 4800 bps: LH5801 source, BASIC installers for the PC-1500 with a RAM module and for the PC-1500A (the code survives `NEW0`), tape recordings (WAV), simulator test |
| [`Saver-Loader/PC-1600/`](Saver-Loader/PC-1600) | **Software Serial port (UART) = Saver/Loader for the PC-1600**: Z-80 source, BASIC installer (1200 to 19200 bps), emulator test, test programs |
| [`Arduino_X07_bridge/`](Arduino_X07_bridge) | Arduino Pro Mini / Nano sketch: the inverting bridge between the Canon X07 and the PC |
| [`SerComet/archive/`](SerComet/archive) | Source of earlier versions of SerComet (v1.5, v1.6 before the Canon X07) |
| [`img/`](img) | Pictures |

The Software UART Saver/Loaders are small machine-language routines that a short BASIC installer puts into a reserved part of the pocket computer's RAM. After that,
`CALL` sends the program in memory to SerComet and another `CALL` loads one from it. On the PC-1500A the routines survive `NEW0`. The machine-language programs are based on the software UART of
[UART7.3 for the PC-1500](https://github.com/Ante1000/Sharp_PC-1500_Software_UART) and
[UART1600 for the PC-1600](https://github.com/Ante1000/Sharp_PC-1600_Software_UART).

## Building the program

Create a Windows Forms project in Visual Studio (.NET Framework 4.7.2), add the files of [`SerComet/`](SerComet) and build. There is nothing else to install.
The settings are kept in `settings.ini` (next to the program, or in `%AppData%\SerComet`).

## Author

Alex Matczewski F4VTS. Bug reports, suggestions, questions, contact: alex.f4vts@gmail.com.
YouTube: [youtube.com/@anteamber](https://www.youtube.com/@anteamber)
