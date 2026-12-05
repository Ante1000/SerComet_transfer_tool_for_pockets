; UART1600 SAVER / LOADER V5.0 for the Sharp PC-1600 (the OLD and NEW ROM revisions): BASIC programs of ANY length (all the memory banks) through the UART,
; 9600 bps 8N1 (fixed), TX = PC7 (OPC, I/O 18H bit 7), RX = PB2 (OPB, I/O 1FH bit 2); CPU about 3.0 MHz.
; The program is walked and stored by the ROM's own routines of the hidden BASIC ROM (bank 3b, page 1), the same ones the ROM's
; SAVE / LOAD use (chain of blocks, 0000 = the end of a block, end of the program, limit below the variables, PRGEND, VARPTR, CURTOP ...):
;   PRGRANGE, SAVENEXTLN, LOADRANGE, LOADSTORE, LOADEND (addresses in the table at ECF0H, see below; the installer checks the ROM)
; Block of the module 3 (D = 1024): EC00H-EFFFH.  CALL &EC00,X = SAVE, CALL &ED00,X = LOAD; X = 1 ok, 2 error (format, checksum), 3 nothing
; received, 4 does not fit.  The file: the program lines (number 2, length 1, bytes up to CR; no end mark) and one byte: the sum of all
; the bytes before it modulo 256; the end of a file = 0.5 s silence.  The host MUST wait 3 ms after every program line (the line is
; stored by the ROM in the meantime: LOADSTORE copies it with LDIR: 21 T per byte, 1.8 ms for 250 bytes; 0.5 ms is enough for a short line).  No other speed.
OPC:  equ 0x18
DDB:  equ 0x1D
OPB:  equ 0x1F
BANK: equ 0x31           ; port 31H: bit 0 page 0, bits 1-3 page 1, bits 4-6 page 2, bit 7 page 3
ROMSEL: equ 0x3D         ; port 3DH (write only), mirror at F07DH: bit 2 = 0 -> page 1 shows the hidden BASIC ROM (bank 3b)
M3D:  equ 0xF07D
FD:   equ 0xF3C7         ; file descriptor: bit 7 = binary SAVE (and not 41H "A", not 2AH "*") -> SAVENEXTLN returns the raw lines
; the five ROM routines are reached through the jump table at ECF0H (the installer patches the addresses for the ROM revision found: OLD or NEW)
VT:         equ 0xECF0
PRGRANGE:   equ VT
SAVENEXTLN: equ VT+3
LOADRANGE:  equ VT+6
LOADSTORE:  equ VT+9
LOADEND:    equ VT+12
BUF:  equ 0xEE00         ; one received line (up to 259 bytes), EE00H-EF02H
SUM:  equ 0xEF80         ; the checksum
SV31: equ 0xEF81         ; the ports as they were
SV3D: equ 0xEF82
SVFD: equ 0xEF83
FLG:  equ 0xEF84         ; 1 = at least one line was stored
TXN:  equ 16             ; delay loop counts (bit = 312 T)
RXH:  equ 8
RXN:  equ 16
LONGTMO: equ 0x2100      ; D x 256 x 256 x 41 T = 30 s
SHORTTMO: equ 0x018F     ; 143 x 256 x 41 T = 0.5 s

 org 0xEC00
;---------------------------------------------------------------- SAVE
SAVE:
 push af
 push bc
 push hl
 ld hl,svbody
 jp common
; common frame: the registers are kept, interrupts off, page 1 = the hidden BASIC ROM; HL = the body
common:
 ex af,af'
 push af
 ex af,af'
 push ix
 push iy
 in a,(OPC)
 push af
 di
 in a,(BANK)
 ld (SV31),a
 and 0xF1
 or 0x06                  ; page 1 := bank 3
 out (BANK),a
 ld a,(M3D)
 ld (SV3D),a
 xor a
 ld (M3D),a
 out (ROMSEL),a           ; bank 3b: the hidden BASIC ROM
 ld a,(FD)
 ld (SVFD),a
 ld a,0x80
 ld (FD),a
 call jhl
 ld a,(SV3D)              ; everything as it was
 ld (M3D),a
 out (ROMSEL),a
 ld a,(SV31)
 out (BANK),a
 ld a,(SVFD)
 ld (FD),a
 pop af
 out (OPC),a
 pop iy
 pop ix
 ex af,af'
 pop af
 ex af,af'
 ld d,0                   ; the status in E -> X of the BASIC
 ei
 pop hl
 pop bc
 pop af
 scf
 ret
jhl:
 jp (hl)

;---------------------------------------------------------------- SAVE body
svbody:
 xor a
 ld (SUM),a
 ld a,0x80
 out (OPC),a              ; idle (high)
 call PRGRANGE
sl:
 call SAVENEXTLN          ; Z = the end, else DE -> the line, B = its length + 3
 jr z,sdone
 ex de,hl
 ld a,(hl)
 inc a
 jr z,sdone               ; FFH where a line number begins: the end mark
ssend:
 ld c,(hl)
 inc hl
 ld a,(SUM)
 add a,c
 ld (SUM),a
 ld a,c
 call tx
 djnz ssend
 jr sl
sdone:
 ld a,(SUM)
 call tx
 ld e,1
 ret

; send the byte A: start, 8 data bits (LSB first), stop; one bit = 312 T = 9600 bps at 3.0 MHz; uses A, C, D, E; B and HL are kept
tx:
 ld c,a
 ld e,10
 or a                     ; CY = 0: the start bit
txb:
 sbc a,a
 and 0x80
 out (OPC),a
 scf
 rr c                     ; the next bit -> CY, ones shifted in: the stop bit
 ld d,TXN
txd:
 dec d
 jr nz,txd
 nop                      ; TXK
 dec e
 jr nz,txb
 ret

 defs VT-$ , 0
 jp 0x7098                ; PRGRANGE   OLD 7098H  NEW 71B3H
 jp 0x6C5E                ; SAVENEXTLN OLD 6C5EH  NEW 6D79H
 jp 0x70E5                ; LOADRANGE  OLD 70E5H  NEW 7200H
 jp 0x6F59                ; LOADSTORE  OLD 6F59H  NEW 7074H
 jp 0x6FC6                ; LOADEND    OLD 6FC6H  NEW 70E1H
 defs 0xED00-$ , 0        ; LOAD must be at ED00H

LOAD:
 push af
 push bc
 push hl
 ld hl,ldbody
 jp common
;---------------------------------------------------------------- LOAD body
ldbody:
 in a,(DDB)
 and 0xFB
 out (DDB),a              ; PB2 = input
 call LOADRANGE
 xor a
 ld (SUM),a
 ld (FLG),a
 ld hl,BUF
 ld de,LONGTMO            ; the first byte: about 30 s
nline:
 call rx                  ; the first byte of a line (or the checksum)
 jr c,tmo1
 ld (hl),c
 inc hl
 call addsum
 ld de,SHORTTMO
 call rx
 jr c,tmo2                ; only one byte: the checksum
 ld (hl),c
 inc hl
 call addsum
 ld de,SHORTTMO
 call rx
 jr c,bad
 ld (hl),c
 inc hl
 call addsum
 ld b,c                   ; the length of the line: that many bytes more (0 = 256: stays inside the buffer, tested below)
nbyte:
 ld de,SHORTTMO
 call rx
 jr c,bad
 ld (hl),c
 inc hl
 call addsum
 djnz nbyte
 ld a,(BUF+2)             ; the line is complete: 1-250?
 dec a
 cp 250
 jr nc,bad
 add a,4                  ; length + 3
 ld hl,BUF
 call LOADSTORE           ; the ROM stores it (and closes the block when it does not fit: 00 00, the next block, 8000H)
 jr c,nofit
 ld a,1
 ld (FLG),a
 ld hl,BUF
 ld de,SHORTTMO
 jr nline
tmo1:                     ; nothing more: no checksum if a line came before; nothing at all: the memory is untouched
 ld a,(FLG)
 or a
 ld e,3
 ret z
 jr bad
tmo2:                     ; one byte was received after a line: the checksum
 ld a,(SUM)
 ld hl,BUF
 sub (hl)
 sub (hl)                 ; the sum of all minus twice the checksum byte = 0 when it is right
 jr nz,bad
 call LOADEND             ; the end mark, PRGEND, PRGBANKE, VARPTR, PRGADR, CURTOP, LBCUR
 ld e,1
 ret
nofit:
 ld e,4
 jr empty
bad:
 ld e,2
empty:                    ; after an error the program area is empty, as after NEW
 push de
 call PRGRANGE
 call LOADEND
 pop de
 ret
addsum:
 ld a,(SUM)
 add a,c
 ld (SUM),a
 ret

; receive a byte: C = the byte, CY = 1 when nothing came before the timeout DE (E x 256 x 41 T, D times); uses A, C, D, E; B, HL kept.
; After the start edge: half a bit, the start bit is checked (a glitch: wait again), then the 8 bits are sampled in the middle,
; and it returns at once after the last bit (the stop bit is not waited for: 1.5 bits are left for the caller).
rx:
 ld c,0
rxp:
 in a,(OPB)
 and 0x04
 jr z,rxs
 dec c
 jr nz,rxp
 dec e
 jr nz,rxp
 dec d
 jr nz,rxp
 scf
 ret
rxs:
 push de
 ld d,RXH
rxh:
 dec d
 jr nz,rxh
 in a,(OPB)               ; the middle of the start bit
 and 0x04
 jr nz,glitch
 ld e,8
 defs 1,0                ; RXP: the pad for the first bit (1 NOP)
rxb:
 ld d,RXN
rxd:
 dec d
 jr nz,rxd
 nop                      ; RXK
 in a,(OPB)               ; the middle of the bit
 and 0x04
 add a,0xFC               ; CY = the bit
 rr c
 dec e
 jr nz,rxb
 pop de
 or a                     ; CY = 0
 ret
glitch:
 pop de
 jr rx
end_sl:
