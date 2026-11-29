![SerComet: a pocket computer talking to a PC](img/imag1.jpg)

# <img src="img/sercomet_icon.png" alt="" width="40" align="top"> SerComet

**Serial file transfer program for pocket computers.** A small Windows program  that sends and receives BASIC programs
between a PC and a pocket computer through a serial port (a USB-UART / USB-RS232 adapter) and also features: a built-in BASIC tokenizer / detokenizer, program editor, Basic checker and Basic repair tool, renumber utility, compare tool, a terminal and a log. It can convert also basic files to audio files (WAV) used to transfer programs to pocket compuiters via their tape (audio) connectors.
For Sharp PC-1500(A) there is created a simple and reliable system of transfer files via Software-serial (instead of TAPE transfer).

Free for personal, non-commercial and educational use ([PolyForm Noncommercial License 1.0.0](LICENSE.md)).

<a href="https://www.buymeacoffee.com/Alex_F4VTS"><img src="SerComet/buymeacoffe.jpg" width="58" alt="Buy me a coffee" title="Buy me a coffee" align="left"></a>
If SerComet saves you time, click the picture to buy the author a coffee.
<br clear="left">

## What it does

- **Send and receive BASIC programs via UART (serial) cable to numerous models of pocket computers (Sharp, Casio, Canon, TRS-80/NEC, other)**
- **Software-serial for Sharp PC-1500(A)** here is created a fast and convenient system of transfer files via Software-serial (no hardware modification needed, just load a machine program into a special part of PC-1500A memory to enable communication with PC in UART standard.)
- **View, Edit, Delete, Rename, Check Basic, Reapir, Renumber, Remove REM**. Practical function while handling Basic programs.
- **Check Basic**: does a basic check of a listing for a chosen machine (line numbers, repeated numbers, GOTO / GOSUB targets, characters, line length, quotation marks and parentheses, keywords, FOR / NEXT, the program size against the free memory of the PC-1500A / PC-1600 ...). The keyword lists of the PC-1500 and PC-1600 are exact. The rules follow the machine model. 
- **Edit / Repair**: a small editor for BASIC text with a **Repair** for the rules of the chosen machine: empty lines, bad REM lines, incorrect colons (after the line number, doubled, at the end of a line), characters that are not allowed, lines without a number, too long lines, lowercase letters in commands, sorting and repeated line numbers. 
- **Generate WAV**: For a traditional transfer via TAPE input/output, SerComet can generate WAV audio files, as well as import WAV files and convert them to Basioc files.

## Computers

| Target | How |
|---|---|
| Sharp PC-1500 | Software Serial through the Software-UART (4800 baud), or RS-232 text through the CE-158(X) |
| Sharp PC-1600 | Software Serial through the Software-UART (1200 to 19200 baud), or its RS-232 port |
| Other Sharp | pocket computers with the 15-pin connector (PC-1350, PC-1360, PC-1450..75, PC-E500 ...), TTL-UART text transfer |
| Casio FX-850P / FX-870P / FX-880P | TTL-UART, 300 to 4800 baud via TTL-UART text transfer |
| Canon X07 | TTL-UART with INVERTED logic, 300 to 4800 baud; needs an inverting converter (FTDI with inverted logic set with FT_Prog, or the Arduino bridge in `Arduino_X07_bridge/`). 
| TRS-80 Model 100 / NEC PC-8201 | simple and reliable with RS-232 cable/converter, 300 to 19200 baud |
| UART Other | any computer with a TTL-UART interface or RS-232 |

## What is in this repository

| Folder | Contents |
|---|---|
| [`SerComet/`](SerComet) | the Windows program: C# WinForms source (.NET Framework 4.7.2): `Form1.cs`, `Form1.Designer.cs`, `Program.cs`, `SerComet.ico` |
| [`Saver-Loader/PC-1500/`](Saver-Loader/PC-1500) | **Software UART = Saver/Loader for the PC-1500(A)**: LOAD and SAVE of BASIC programs through the software UART, 4800 bps: LH5801 source, BASIC installers for the PC-1500 with a RAM module and for the PC-1500A (the code survives `NEW0`), tape recordings (WAV), simulator test |
| [`Saver-Loader/PC1600_experimental/`](Saver-Loader/PC1600_experimental) | **Saver/Loader for the PC-1600**: Z-80 source, BASIC installer (1200 to 19200 bps), emulator test, test programs |
| [`img/`](img) | pictures |

The Software UART - Saver/Loaders are small machine-language routines that a short BASIC installer puts in the reserved part of RAM of the pocket computer; after that
`CALL` sends the program in memory to SerComet and `CALL` loads one from it. On PC-1500A the programs are preserved even if NEW0 is done. Machine programs are based on the software UART of
[UART7.3 for the PC-1500](https://github.com/Ante1000/Sharp_PC-1500_Software_UART) and
[UART1600 for the PC-1600](https://github.com/Ante1000/sharp_pc-1600_software_uart).

## Building the program

Create a Windows Forms project in Visual Studio (.NET Framework 4.7.2), add the files of [`SerComet/`](SerComet) and build. There is nothing else to install.
The settings are kept in `settings.ini` (next to the program, or in `%AppData%\SerComet`).

## Author

Alex Matczewski F4VTS. Bug reports, suggestions, questions, contact: alex.f4vts@gmail.com.
YouTube: [youtube.com/@anteamber](https://www.youtube.com/@anteamber)
