; boot.s - the boot block, from IK+ enhanced: loads the game with the 4489_byteloader and gives it the whole machine
;
; The disk is an ordinary 880K one with no file system (engine/tools/build_disk.py):
;
;	$000-$3FF	this boot block. The build works out its checksum
;	$400-$5FF	the file table
;	$600-		the files, one after another
;
; The file table:
;	+$00	'SSFT'
;	+$04	version.w (1), count.w
;	+$08	where to start the game
;	+$0C	where to write BootInfo, below
;	+$10	for each file, four longs: offset on the disk, length, flags, address. Flag bit 0: nothing on the disk, clear
;		the memory instead. Bit 1: may fail (one try, then cleared); for saves. Bit 2: call it before the next one is loaded, with
;		a1 = the word where the loader keeps the cylinder that the head is on: a picture to look at (loading.s)
;
; While Kickstart is still there it finds the drive booted from and the memory fitted. Then it takes the machine over,
; copies its loader out of the way and loads the files. An error is tried again for ever; after 8 the screen turns red.
;
; Memory while loading: file table $7C000, loader $7C200, MFM buffer $7C800, stack below $80000. Files may go anywhere
; else from $400 up. All of it is the game's once it starts.

FT_OFFSET       equ     $400                    ; the file table on the disk
FT_SIZE         equ     512
FT_MAX          equ     (FT_SIZE-16)/16         ; 31 files
FILE_TABLE      equ     $7c000
LOADER          equ     $7c200
MFM_BUF         equ     $7c800                  ; $1760 words, to $7F6C0
STACK           equ     $80000

CUSTOM          equ     $dff000
INTENA          equ     $09a
INTREQ          equ     $09c
DMACON          equ     $096
COLOR00         equ     $180

_LVOSuperState  equ     -$96
_LVOOpenDevice  equ     -$1bc

	org	0
	dc.b	'DOS',0
	dc.l	0                               ; checksum (build_disk.py)
	dc.l	880                             ; root block (there is none: Workbench calls the disk NDOS)

;------------------------------------------------------------------------------
; Kickstart calls here with a6 = ExecBase and a1 = the boot IORequest
; (trackdisk.device, the unit booted from).
BootEntry:
        movem.l $14(a1),a4-a5                   ; IO_DEVICE, IO_UNIT: the boot drive's unit
; the drive booted from: trackdisk.device's units 3 .. 0 opened in turn (an
; IORequest on the stack) until one is the boot IORequest's unit (DF0 if none
; is). Never closed: the machine is taken over next.
        movea.l $a(a4),a4                       ; the device's name (ln_Name)
        lea     -$30(a7),a7
        movea.l a7,a3
        moveq   #3,d7
.unit:  movea.l a4,a0
        movea.l a3,a1
        move.l  d7,d0
        moveq   #0,d1
        jsr     _LVOOpenDevice(a6)
        tst.b   d0
        bne.b   .next
        cmpa.l  $18(a3),a5                      ; IO_UNIT: the one booted from?
        beq.b   .found
.next:  dbra    d7,.unit
        moveq   #0,d7
.found: lea     BootDrive(pc),a0                ; (copied with the loader below)
        move.l  d7,(a0)

; the memory fitted: how much chip memory, and the largest piece of any other kind
        move.l  $3e(a6),4(a0)                   ; MaxLocMem
        move.b  $129(a6),4(a0)                  ; AttnFlags, where that is always 0: which processor
        movea.l $142(a6),a2                     ; MemList
.mem:   move.l  (a2),d0                         ; the next one: 0 after the last
        beq.b   .memdone
        btst    #1,$f(a2)                       ; mh_Attributes: MEMF_CHIP
        bne.b   .memnext
        movem.l $14(a2),d1-d2                   ; mh_Lower, mh_Upper
        sub.l   d1,d2
        lea     16(a0),a1                       ; all of its kind: $C00000 to $DFFFFF is as slow as chip memory,
        move.l  d1,d3
        swap    d3
        sub.w   #$c0,d3
        cmp.w   #$20,d3
        bcs.b   .slow
        addq.l  #4,a1                           ; and the rest is fast
.slow:  add.l   d2,(a1)
        cmp.l   12(a0),d2
        bls.b   .memnext
        movem.l d1-d2,8(a0)
.memnext:
        movea.l d0,a2
        bra.b   .mem
.memdone:

        jsr     _LVOSuperState(a6)              ; supervisor mode (Kickstart's own way,
                                                ; whatever the vector base)
        ori.w   #$0700,sr                       ; no interrupts
        lea     CUSTOM,a0
        move.w  #$7fff,INTENA(a0)               ; all off
        move.w  #$7fff,DMACON(a0)
        move.w  #$7fff,INTREQ(a0)               ; none pending
        clr.w   COLOR00(a0)                     ; a black screen while loading
        lea     STACK,a7
        lea     Loader(pc),a1                   ; the loader, up out of the way
        lea     LOADER,a2
        movea.l a2,a3
        move.w  #(LoaderEnd-Loader)/4-1,d0
.copy:  move.l  (a1)+,(a2)+
        dbra    d0,.copy
        jmp     (a3)

;------------------------------------------------------------------------------
; The loader, run at LOADER.
	cnop	0,4
Loader:
        move.l  #FT_OFFSET,d0                   ; the file table
        move.l  #FT_SIZE,d1
        lea     FILE_TABLE,a0
        bsr.w   LoadIt
        lea     FILE_TABLE,a4
        cmpi.l  #'SSFT',(a4)
        bne.b   .bad
        move.w  6(a4),d5                        ; count
        lea     16(a4),a4                       ; the first entry
        bra.b   .more
.file:  movem.l (a4)+,d0-d2/a0                  ; offset, length, flags, address
        btst    #0,d2
        bne.b   .clear
        btst    #1,d2
        bne.b   .once
        bsr.w   LoadIt
        btst    #2,-5(a4)                       ; (d2 is gone)
        beq.b   .more
        move.w  d5,-(a7)
        move.l  a4,-(a7)
        lea     LoaderState(pc),a1
        jsr     (a0)
        movea.l (a7)+,a4
        move.w  (a7)+,d5
        bra.b   .more
.once:  bsr.w   LoadOnce                        ; one try (the save)
        tst.l   d7
        beq.b   .more
.clear: lsr.l   #1,d1                           ; (lengths are even)
        bra.b   .zend
.zero:  clr.w   (a0)+
.zend:  subq.l  #1,d1
        bcc.b   .zero
.more:  dbra    d5,.file
        movea.l FILE_TABLE+12,a0                ; tell the game about the machine
        movem.l BootDrive(pc),d0-d5
        movem.l d0-d5,(a0)
        lea     STACK,a7
        movea.l FILE_TABLE+8,a0                 ; the entry: jmp (a0), a0 = it
        jmp     (a0)
.bad:   move.w  #$f00,CUSTOM+COLOR00            ; no file table: red, and stop
        bra.b   .bad

; LoadIt - d0 = offset, d1 = length, a0 = destination: the byteloader, tried
; until it works. Keeps a0-a5 and d5.
LoadIt: moveq   #0,d6                           ; failures
.try:   bsr.b   LoadOnce
        tst.l   d7
        beq.b   .ok
        addq.w  #1,d6                           ; after 8 failures: red while trying
        cmp.w   #8,d6
        bcs.b   .try
        move.w  #$f00,CUSTOM+COLOR00
        bra.b   .try
.ok:    rts

; LoadOnce - the byteloader once: d7 = 0 if it worked. Keeps d0-d1, d5-d6, a0-a5.
LoadOnce:
        movem.l d0-d1/d5-d6/a0-a5,-(a7)
        move.l  BootDrive(pc),d2                ; the drive booted from
        lea     MFM_BUF,a1
        bsr.w   ByteLoader
        move.l  d0,d7
        movem.l (a7)+,d0-d1/d5-d6/a0-a5
        rts

; set before the loader is copied; the game gets a copy (boot_info in startup.s)
BootDrive:      dc.l    0                       ; 0-3
                dc.l    0                       ; bytes of chip memory; its first byte is exec's AttnFlags
                dc.l    0,0                     ; the largest piece of other memory: address, bytes
                dc.l    0,0                     ; all of the slow memory, and of the fast

; the 4489_byteloader (byteloader.i): d0 = offset on the disk, d1 = length,
; d2 = drive, a0 = destination, a1 = MFM buffer -> d0 = 0 if it worked; uses
; every register
	cnop	0,4
ByteLoader:
	include "byteloader.i"
LoaderState	equ	*-2
	cnop	0,4
LoaderEnd:                                      ; (the loader copied to LOADER ends here)

	ifgt	*-1024
	fail	"the bootblock is over 1024 bytes"
	endc
	ifgt	LOADER+LoaderEnd-Loader-MFM_BUF
	fail	"the loader runs into its MFM buffer"
	endc
	dcb.b	1024-*,0
