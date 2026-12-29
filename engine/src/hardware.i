; hardware.i - custom chip registers, as offsets from CUSTOM
CUSTOM		equ	$dff000
DMACONR		equ	$002
VPOSR		equ	$004
INTENAR		equ	$01c
INTREQR		equ	$01e
JOY0DAT		equ	$00a
JOY1DAT		equ	$00c
POTINP		equ	$016
POTGO		equ	$034
BLTCON0		equ	$040
BLTCON1		equ	$042
BLTAFWM		equ	$044
BLTALWM		equ	$046
BLTCPTH		equ	$048
BLTBPTH		equ	$04c
BLTAPTH		equ	$050
BLTDPTH		equ	$054
BLTSIZE		equ	$058
BLTADAT		equ	$074
BLTCMOD		equ	$060
BLTBMOD		equ	$062
BLTAMOD		equ	$064
LISAID		equ	$07c
BLTAPTL		equ	$052
BLTBDAT		equ	$072
BLTDMOD		equ	$066
COP1LCH		equ	$080
COP2LCH		equ	$084
VHPOSR		equ	$006
COPJMP1		equ	$088			; never from the CPU while the blitter works: on the original chips that can send a blit astray
COPJMP2		equ	$08a
DIWSTRT		equ	$08e
DIWSTOP		equ	$090
DDFSTRT		equ	$092
DDFSTOP		equ	$094
DMACON		equ	$096
INTENA		equ	$09a
INTREQ		equ	$09c
BPL1PTH		equ	$0e0
BPL2PTH		equ	$0e4
BPL3PTH		equ	$0e8
BPL4PTH		equ	$0ec
BPL5PTH		equ	$0f0
BPLCON0		equ	$100
BPLCON1		equ	$102
BPLCON2		equ	$104
BPLCON3		equ	$106
SPR0PTH		equ	$120
SPR0POS		equ	$140
BPL1MOD		equ	$108
BPL2MOD		equ	$10a
BPLCON4		equ	$10c
COLOR00		equ	$180
BEAMCON0	equ	$1dc
FMODE		equ	$1fc

; wait for the blitter. The first read is for early Agnus chips, whose busy bit can be late. a6 = CUSTOM
WAITBLIT	macro
	tst.b	DMACONR(a6)
.wait\@:
	btst	#6,DMACONR(a6)
	bne.s	.wait\@
	endm
