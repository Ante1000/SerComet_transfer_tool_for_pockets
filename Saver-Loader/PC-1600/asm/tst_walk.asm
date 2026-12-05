; PC-1600 program chain WALKER: a READ-ONLY test tool (it writes only its own result area at EF00H).
; Placed in the module-3 work block (D = 1024 -> EC00H-EFFFH) by Basic/tst_chain.bas, started with CALL &EC00 (any program in the
; memory, also a long one in a RAM module): it walks the BASIC program of the area selected by TITLE exactly like the ROM's own
; SAVE does (PRGRANGE 7098H + SAVENEXTLN 6C5EH (OLD revision addresses) of the hidden BASIC ROM): from the start (PRGSTART / PRGBANKS), line by line
; (number 2, length 1, bytes up to CR), line number 0000 = end of the block -> the next block (TITLE + block -> bits 4-6 of port 31H,
; address 8000H), FFH = end of the program, or the end address / end block reached.
; It records, never changes anything else: port 31H is restored, no BASIC pointer is written.
;
; RESULTS at EF00H (bytes):
;  00 status: 1 end address reached, 2 FFH end mark, 3 block above 6, 4 line of length 0, 5 address reached F000H
;  01 TITLE   02-03 start address  04 start block   05-06 end address (pointer)  07 end block (pointer)
;  08-09 lines   0B blocks visited   0C-0E bytes of all the lines (24 bit)   0F-10 last line number (high, low)
;  11-12 final address  13 final block  14 port 31H at the entry  18 1 = the pointers agree with the walk
;  20.. block records of 12 bytes: +0 block, +1 TITLE entry of it (ADTBL), +2 port 31H after selecting it, +3-4 address of the
;  first line, +5-6 address of the 0000 mark (0 if none), +7-8 lines, +9-10 first line number (high, low)
;  SNAPSHOT: 80 F015-F02C (24)  98 F1C1-F1DA (26)  B2 F860-F869 (10)  BC F899-F89F (7)  C3 FE3C-FE41 (6)  C9 F3BC-F3BE (3)
;            CC F0AE-F0AF (2)  CE first 8 bytes of the program  D6 ROM 188BH  DE ROM 157CH  E6 ROM 1529H  EE ROM 2339H (8 each)
RES:   equ 0xEF00
TITLE: equ 0xF1D5
BANK:  equ 0x31
REC:   equ 12

 org 0xEC00
walk:
 push af
 push bc
 push de
 push hl
 push ix
 di
 ld hl,RES
 ld de,RES+1
 ld bc,0x67
 ld (hl),0
 ldir                    ; RES..RES+67H := 0
 in a,(BANK)
 ld (RES+0x14),a         ; port 31H as it is now (restored at the end)
 ld a,(TITLE)
 ld (RES+1),a
 cp 1
 jr nc,wmod
 ld a,(0xF02B)           ; slot 0: PRGBANKS, PRGSTART, PRGBANKE, PRGEND
 ld (RES+4),a
 ld hl,(0xF865)
 call swp
 ld (RES+2),hl
 ld a,(0xF02C)
 ld (RES+7),a
 ld hl,(0xF867)
 call swp
 ld (RES+5),hl
 jr wgo
wmod:
 ld hl,0xF019            ; slot 1: the 6 bytes start, block, end, block
 jr z,wm1
 ld hl,0xF023            ; slot 2
wm1:
 ld de,RES+2
 ld bc,6
 ldir
wgo:
 ld hl,(RES+2)
 ld (RES+0x11),hl
 ld a,(RES+4)
 ld (RES+0x13),a
 call selprg
 call newblk
 ld hl,(RES+2)           ; the first 8 bytes of the program, the start block is mapped
 ld de,RES+0xCE
 ld bc,8
 ldir
loop:
 ld hl,(RES+5)           ; the end address and the end block reached?
 ld de,(RES+0x11)
 or a
 sbc hl,de
 jr nz,notend
 ld a,(RES+0x13)
 ld b,a
 ld a,(RES+7)
 sub b
 jr nz,notend
 ld a,1
 jp fin
notend:
 ex de,hl                ; HL = the address of the line
 ld a,(hl)
 inc a
 jr nz,l1
 ld a,2                  ; FFH where a line number begins: the end mark
 jp fin
l1:
 dec a
 inc hl
 or (hl)
 dec hl
 jr nz,isl
 call recmk              ; 0000: the end of the block, HL = the address of the mark
 ld a,(RES+0x13)
 inc a
 ld (RES+0x13),a
 cp 7
 jr c,nb1
 ld a,3
 jp fin
nb1:
 call selprg
 ld hl,0x8000
 ld (RES+0x11),hl
 call newblk
 jr loop
isl:
 push hl
 pop ix                  ; IX = the line
 ld a,(ix+2)
 or a
 jr nz,l2
 ld a,4
 jp fin
l2:
 ld c,a
 ld b,0
 inc bc
 inc bc
 inc bc                  ; BC = length + 3
 ld hl,(RES+0x16)        ; the first line of the block: remember its number
 push hl
 ld de,7
 add hl,de
 ld a,(hl)
 inc hl
 or (hl)
 pop hl
 jr nz,l3
 ld de,9
 add hl,de
 ld a,(ix+0)
 ld (hl),a
 inc hl
 ld a,(ix+1)
 ld (hl),a
l3:
 ld hl,(RES+0x16)        ; lines of the block + 1
 ld de,7
 add hl,de
 inc (hl)
 jr nz,l4
 inc hl
 inc (hl)
l4:
 ld hl,(RES+8)           ; all the lines + 1
 inc hl
 ld (RES+8),hl
 ld hl,(RES+0x0C)        ; all the bytes + BC
 add hl,bc
 ld (RES+0x0C),hl
 jr nc,l5
 ld hl,RES+0x0E
 inc (hl)
l5:
 ld a,(ix+0)
 ld (RES+0x0F),a
 ld a,(ix+1)
 ld (RES+0x10),a
 push ix
 pop hl
 add hl,bc
 ld (RES+0x11),hl        ; the next line
 ld a,h
 cp 0xF0
 jp c,loop
 ld a,5
fin:
 ld (RES),a
 ld hl,(RES+5)           ; do the end pointers agree with the walk?
 ld de,(RES+0x11)
 or a
 sbc hl,de
 jr nz,f1
 ld a,(RES+0x13)
 ld b,a
 ld a,(RES+7)
 cp b
 jr nz,f1
 ld a,1
 ld (RES+0x18),a
f1:
 ld hl,0xF015
 ld de,RES+0x80
 ld bc,24
 ldir
 ld hl,0xF1C1
 ld de,RES+0x98
 ld bc,26
 ldir
 ld hl,0xF860
 ld de,RES+0xB2
 ld bc,10
 ldir
 ld hl,0xF899
 ld de,RES+0xBC
 ld bc,7
 ldir
 ld hl,0xFE3C
 ld de,RES+0xC3
 ld bc,6
 ldir
 ld hl,0xF3BC
 ld de,RES+0xC9
 ld bc,3
 ldir
 ld hl,0xF0AE
 ld de,RES+0xCC
 ld bc,2
 ldir
 ld a,(RES+0x14)         ; port 31H as before: the ROM is visible again
 out (BANK),a
 ld hl,0x188B
 ld de,RES+0xD6
 ld bc,8
 ldir
 ld hl,0x157C
 ld de,RES+0xDE
 ld bc,8
 ldir
 ld hl,0x1529
 ld de,RES+0xE6
 ld bc,8
 ldir
 ld hl,0x2339
 ld de,RES+0xEE
 ld bc,8
 ldir
 pop ix
 pop hl
 pop de
 pop bc
 pop af
 ei
 ret

; (PC-1500 notation) HL = (low, high) as stored -> HL = address with bit 15 set, as the ROM does for PRGSTART / PRGEND
swp:
 ld a,l
 or 0x80
 ld l,h
 ld h,a
 ret

; the ROM's SELPRGBANK: block A -> (TITLE + A) AND 70H -> bits 6-4 of port 31H; an empty entry changes nothing
selprg:
 ld c,a
 ld b,0
 ld hl,TITLE
 add hl,bc
 in a,(BANK)
 and 0x8F
 ld b,a
 ld a,(hl)
 or a
 ret z
 and 0x70
 or b
 out (BANK),a
 ret

; a new block record (the first address is (RES+11H), the block (RES+13H))
newblk:
 ld hl,(RES+0x16)
 ld a,h
 or l
 jr nz,nb2
 ld hl,RES+0x20-REC
nb2:
 ld de,REC
 add hl,de
 ld (RES+0x16),hl
 push hl
 pop ix
 ld a,(RES+0x13)
 ld (ix+0),a
 ld c,a
 ld b,0
 ld hl,TITLE
 add hl,bc
 ld a,(hl)
 ld (ix+1),a
 in a,(BANK)
 ld (ix+2),a
 ld hl,(RES+0x11)
 ld (ix+3),l
 ld (ix+4),h
 ld hl,RES+0x0B
 inc (hl)
 ret

; HL = the address of a 0000 mark -> into the current record
recmk:
 ld de,(RES+0x16)
 push hl
 ld hl,5
 add hl,de
 pop de
 ld (hl),e
 inc hl
 ld (hl),d
 ret
walk_end:
