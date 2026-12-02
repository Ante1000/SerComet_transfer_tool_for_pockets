; BX: reads or writes bytes of the 8000H-BFFFH window in a chosen bank (IOCS BANKREAD 0193H, BANKSET 0190H of the PC-1600)
; parameters (POKE them): C100 = bank 0-7, C101/C102 = address in the window (low, high; 8000H-BFFFH), C103 = count 1-200,
;                         C104 = 0 read / 1 write; data buffer C110-C1D7; result C105 = 0 ok, 1 bank error, 2 address error
 org 0C200h
bx:
 push af
 push bc
 push de
 push hl
 ld hl,(0C101h)
 ld a,h
 cp 80h
 jr c,bad2            ; below 8000H
 cp 0C0h
 jr nc,bad2           ; C000H and above
 ld a,(0C103h)
 or a
 jr z,bad2            ; count 0
 cp 201
 jr nc,bad2           ; more than 200
 ld c,a
 ld b,0
 add hl,bc            ; HL = end + 1
 ld a,h
 cp 0C0h
 jr c,okend
 jr nz,bad2
 ld a,l
 or a
 jr nz,bad2           ; the end is beyond BFFFH
okend:
 di
 ld b,2               ; page 2 = 8000H-BFFFH
 call 0193h           ; BANKREAD: A = the bank now
 ld (0C106h),a
 ld a,(0C100h)
 ld b,2
 call 0190h           ; BANKSET
 jr c,bad1
 ld a,(0C103h)
 ld c,a
 ld b,0
 ld hl,(0C101h)
 ld de,0C110h
 ld a,(0C104h)
 or a
 jr z,rd
 ex de,hl             ; write: HL = buffer, DE = window
rd:
 ldir
 xor a
 jr fin
bad1:
 ld a,1
 jr fin
bad2:
 ld a,2
 ld (0C105h),a
 jr out
fin:
 ld (0C105h),a
 ld a,(0C106h)
 ld b,2
 call 0190h           ; the old bank back
 ei
out:
 pop hl
 pop de
 pop bc
 pop af
 ret
