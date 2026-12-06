; UART1500 SAVER / LOADER V2 for the Sharp PC-1500(A): BASIC programs through the software UART, 4800 bps 8N1 (fixed).
; TX = PC7 (port C &F008 bit 7, 60-pin connector pin 10), RX = PB2 (CMT IN, pin 27) by default or PB0 (pin 9); CPU LH5801 1.3 MHz.
; The bit routines are those of UART7.3 (SEROUT/SERIN v6.2 by Alex F4VTS, tested on a real PC-1500A); the BASIC program is sent / received
; directly from / into the program memory, and a few routines of the system ROM (the same in A01, A03 and A04) do the housekeeping.
; The file is the bytes of the BASIC program as they lie in the memory (tokens) followed by one byte: the sum of all the
; bytes before it, modulo 256 (the same file as for the PC-1600). The end of a received file is 0.5 s without a byte.
; Pointers of the BASIC (from the ROM, NEW): &7865/&7866 = start of the program (high byte first), &7867/&7868 = the
; address of the end marker FFH after the last line, &7869/&786A = the start of the "edit" (NEW sets it to the start of the program),
; &7864 = the high byte of the end of the RAM + 1.
; CALL SAVE,X sends the program (X = 1 when done). CALL LOAD,X waits up to 30 s for a file, stores it from the start of the
; program, puts the end marker FFH after the last line and sets the end pointer:
; X = 1 ok, 2 checksum error, 3 nothing received, 4 does not fit. After an error 2 or 4 the memory is left empty (as after NEW).
; The BREAK key ends the waiting of LOAD at once (a flag of the LH5811, polled; the key is cleared again): nothing received -> X = 3 and the
; program is untouched; in the middle of a file -> X = 2 (or 1 when the file was complete) as after a time-out.
; Type NEW before LOAD (an old program would stay behind the received one only as garbage; NEW also clears the variables).
; Without a variable (CALL LOAD) it works too. The code has no buffers and no internal absolute addresses: it can be placed anywhere.
; ROM routines used (identical in A01, A03, A04; they are reached with the VEJ / VMJ / SJP of the ROM, none is called inside a bit loop):
;   VEJ (CC) dd   at DDC8   X := the 16-bit value at &78dd (high byte first); A := XH; uses 4 bytes of the stack; Y and U unchanged
;   VEJ (CA) dd   at C001   the 16-bit value at &78dd := X; A and U are destroyed, X and Y unchanged
;   VMJ (A6)      at E451   BREAK key pressed?  BII #(&F00B),2: Z = 0 when yes
;   SJP &D09C     DEL_DIM_VAR_1: if the end of the program has reached the dimensioned variables (VAR_START, &7899) they are deleted (as the ROM does
;                 after entering a program line)
; The sum of the received bytes is kept on the stack (no register is free in the receive loop), the sum of the sent bytes in UH.
; The bit loops and their constants are those of UART7.3 (4800 bps): KB = 17, KS = KB+2, KI = KB+7, KH = 12; KT = 19 instead of 26
; (the second end test and the sum of SAVE are now executed between two characters: the character takes the same time as before, 10.2 bit times).
; DB = &FB, BM = 4 (PB2) or DB = &FE, BM = 1 (PB0): the installer patches them.
KB = 17
KS = KB+2
KI = KB+7
KT = 19
KH = 12
DB = &FB
BM = 4
PS = &7865
PE = &7867
EDT = &7869
RAMH = &7864
IFR = &F00B
DELVAR = &D09C
;---------------------------------------------------------------- LOAD
LOAD:
 RIE                 ; no interrupts (timing!)
 ANI #(IFR),&FD      ; forget an old BREAK
 VEJ &CC,PS          ; X = start of the program
 VEJ &CA,EDT         ; "edit start" := X, as NEW does (A and U are destroyed)
 LDI YH,&F0
 LDI YL,&0D          ; Y = &F00D (DDB, direction register of port B)
 ANI #(Y),DB         ; PB0 or PB2 = input
 INC Y
 INC Y               ; Y = &F00F (port B)
 LDI A,0
 PSH A               ; the sum of the received bytes (on the stack)
 LDI UH,0            ; time-out of the 1st character: 18*256*256 loops ~ 30 s
 LDI A,18
WH: BII #(Y),BM      ; wait for the idle state (1 = mark)
 BZR+ WL             ; line = mark -> wait for the start bit
 LOP UL,WH
 VMJ &A6             ; BREAK pressed? (once in 256 loops)
 BZR+ DONE
 DEC UH
 BZR- WH
 DEC A
 BZR- WH
 BCH+ DONE           ; time-out
WL: BII #(Y),BM      ; wait for the edge 1->0 (start bit)
 BZS+ START          ; line = space -> start bit
 LOP UL,WL
 VMJ &A6             ; BREAK pressed? (once in 256 loops)
 BZR+ DONE
 DEC UH
 BZR- WL
 DEC A
 BZR- WL
 BCH+ DONE           ; time-out
START: LDI UL,KH     ; ~half of the start bit
HALF: LOP UL,HALF
 BII #(Y),BM         ; middle of the start bit: still 0?
 BZR- WL             ; no -> noise, keep waiting
 LDI UH,8            ; 8 data bits
BIT: LDI UL,KB       ; bit loop
RDLY: LOP UL,RDLY
 NOP                 ; (fine tuning: +10 cycles)
 NOP
 BII #(Y),BM
 SEC
 BZR+ RONE           ; mark -> bit = 1
 REC
RONE: ROR            ; LSB first
 DEC UH
 BZR- BIT
 SIN X               ; store the character, X++
 STA UH              ; (UH = 0 after the loop)
 POP A
 REC
 ADC UH
 PSH A               ; sum := sum + the character
 LDA XH
 CPA (RAMH)
 BCS+ FULL           ; the next byte would not fit into the RAM
 LDI UH,77           ; time-out between characters: 77*256 loops ~ 0.5 s
 LDI A,1
 BCH- WH             ; wait for the stop bit and the next character
FULL: LDI UL,4       ; if the checksum is wrong: 4 = does not fit
 BCH+ D2
DONE: LDI UL,2       ; if the checksum is wrong: 2 = checksum error
D2: POP A            ; the sum of all the bytes received, the checksum too
 STA UH
 STX Y               ; Y = the end of the file
 VEJ &CC,PS          ; X = start (A = XH)
 CPA YH
 BZR+ GOT
 LDA XL
 CPA YL
 BZS+ NONE           ; X = start: nothing received
GOT: DEC Y           ; Y = the checksum byte
 LDA (Y)
 SHL                 ; 2 * checksum = the sum of all (checksum included) when the file is right
 CPA UH
 BZS+ OK
 LDA UL              ; error 2 or 4: X = start, the memory is left empty
 BCH+ COM
OK: LDX Y            ; X = the checksum byte: the end marker goes there
 LDI A,1
COM: STA YL          ; the code (Y is free now)
 ORI (X),&FF         ; the end marker after the last line (X = start after an error)
 VEJ &CA,PE          ; end pointer := X
 SJP DELVAR          ; dimensioned variables that were overwritten are deleted
 LDA YL
 STA XL
 BCH+ FIN
NONE: LDI XL,3
FIN: LDI XH,0        ; X = the code, C=1: BASIC writes X into the variable of CALL LOAD,X
 ANI #(IFR),&FD      ; the BREAK key is used up
 SEC
 SIE                 ; interrupts on again for BASIC
 RTN
;---------------------------------------------------------------- SAVE
SAVE:
 RIE                 ; no interrupts (timing!)
 VEJ &CC,PS          ; X = start of the program
 LDI UH,0            ; UH = the sum of the bytes sent
 LDI YH,&F0
 LDI YL,&08          ; Y = &F008 (port C)
 ORI #(Y),&80        ; PC7 = idle (mark) ...
 LDI UL,KI           ; ... for ~1 bit before the first start bit
IDLE: LOP UL,IDLE
TEST: LDA XL         ; X = the end marker (the byte after the last line)?
 CPA (PE+1)
 BZR+ CHAR
 LDA XH
 CPA (PE)
 BZR+ CHAR
 LDA UH
 STA (X)             ; the checksum replaces the end marker FFH for the time of the transmission
CHAR: LDA (X)        ; A = character
 ANI #(Y),&7F        ; start bit (space)
 SEC
 ROR                 ; C = bit 0, sentinel 1 -> bit 7 of A
 LDI UL,KS           ; length of the start bit
SDLY: LOP UL,SDLY
 NOP
OUT: BCS+ SONE       ; send the bit in C
 REC                 ; (alignment: the write in the same cycle)
 ANI #(Y),&7F        ; bit 0 (space)
 BCH+ BDLY
SONE: ORI #(Y),&80   ; bit 1 (mark)
 NOP                 ; (equal branch lengths)
 SEC
BDLY: LDI UL,KB      ; length of a data bit
DLY: LOP UL,DLY
 REC                 ; (fine tuning: +4 cycles)
 SHR                 ; C = next bit
 BII A,&FF           ; A = 0 -> 8 bits sent
 BZR- OUT
 NOP                 ; (alignment of the last data bit)
 NOP
 REC
 ORI #(Y),&80        ; stop bit (mark)
 LDI UL,KT           ; length of the stop bit (about 1.1 bits)
TDLY: LOP UL,TDLY
 LDA XL              ; the byte at the end pointer (the checksum) sent?
 CPA (PE+1)
 BZR+ NXT
 LDA XH
 CPA (PE)
 BZS+ SEND2
NXT: LDA UH          ; sum := sum + the byte sent
 REC
 ADC (X)
 STA UH
 INC X
 BCH- TEST           ; next character
SEND2: LDI A,&FF
 STA (X)             ; the end marker FFH back (X = end)
 LDI XH,0
 LDI XL,1
 SEC                 ; C=1: BASIC writes X = 1 into the variable of CALL SAVE,X
 SIE                 ; interrupts on again for BASIC
 RTN
