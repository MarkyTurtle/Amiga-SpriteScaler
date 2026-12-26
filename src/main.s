; main.s - Amiga sprite scaler: the program
;
; Every size of every image is made in advance (tools/make_ladder.py). Each frame only picks sizes and draws them.
; Modules hold code and have no sections of their own, so that tests can include them singly.

	include	"hardware.i"
	include	"scaler.i"

	section	program,code
	include	"startup.s"

; in: a6 = CUSTOM. Returns when the left mouse button is pressed
run_demo:
	bsr	display_on
	move.w	vblank_count,last_vblank

.frame:
	bsr	wait_for_swap
	move.w	vblank_count,d0
	move.w	d0,d1
	sub.w	last_vblank,d0
	move.w	d1,last_vblank
	move.w	d0,elapsed

	bsr	move_objects
	bsr	sort_objects
	move.l	back_clear,a4
	bsr	clear_drawn
	move.l	back_buffer,a1
	move.l	back_clear,a4
	bsr	draw_scene
	move.w	d0,d1
	move.w	elapsed,d0
	move.l	back_buffer,a1
	WAITBLIT
	bsr	draw_readout
	bsr	show_back_buffer

	btst	#6,$bfe001
	bne.s	.frame
	bra	wait_for_swap

last_vblank:	dc.w	0
elapsed:	dc.w	0

	include	"display.s"
	include	"scene.s"
	include	"draw.s"
	include	"readout.s"
	include	"cull.s"
	include	"cache.s"
	include	"compose.s"
	include	"rotate.s"

	section	tables,data
	include	"tables.i"

; x stays clear of the middle, so that nothing reaches the camera while it is on the screen
SCENE	macro
	dc.w	\1,Z_NEAR+(Z_FAR-Z_NEAR)*\2/OBJECTS
	dc.l	\3_ladder
	endm
objects:
	SCENE	-230,0,rock
	SCENE	300,1,tree
	SCENE	-420,2,tree
	SCENE	240,3,tower
	SCENE	700,4,rock
	SCENE	-260,5,tree
	SCENE	-800,6,tower
	SCENE	230,7,rock
	SCENE	-240,8,tower
	SCENE	520,9,tree
	SCENE	-600,10,rock
	SCENE	250,11,tree
	SCENE	-330,12,rock
	SCENE	900,13,tower
	SCENE	-250,14,tree
	SCENE	380,15,rock

draw_order:
OBJ	set	0
	rept	OBJECTS
	dc.l	objects+OBJ*OBJECT
OBJ	set	OBJ+1
	endr

	section	lists,bss
clear_list_a:	ds.b	CLEAR_ENTRY*(OBJECTS+1)
clear_list_b:	ds.b	CLEAR_ENTRY*(OBJECTS+1)

	section	copper,data_c
; lines are screen lines plus $2c. The sky and ground are colour 0, so they cost no bitplane and no clearing
BAND	macro
	dc.w	((\1+$2c)<<8)|1,$fffe,COLOR00,\2
	endm
copper_list:
	dc.w	BPLCON0,$0200			; no planes until the pointers are loaded
	dc.w	COLOR00,$0000
	dc.w	$1c01,$fffe			; the interrupt changes the pointers before this
copper_planes:
	dc.w	BPL1PTH+0,0,BPL1PTH+2,0
	dc.w	BPL1PTH+4,0,BPL1PTH+6,0
	dc.w	BPL1PTH+8,0,BPL1PTH+10,0
	dc.w	BPL1PTH+12,0,BPL1PTH+14,0
	dc.w	BPLCON0,(PLANES<<12)|$0200
	BAND	0,$036
	BAND	14,$047
	BAND	28,$158
	BAND	42,$269
	BAND	54,$37a
	BAND	64,$48b
	BAND	74,$69c
	BAND	82,$8ac
	BAND	90,$abc
	BAND	96,$cb9
	BAND	100,$453
	BAND	104,$563
	BAND	110,$573
	BAND	118,$673
	BAND	130,$683
	BAND	146,$783
	BAND	166,$793
	BAND	190,$893
	dc.w	$ffdf,$fffe			; past line 255
	dc.w	$2c01,$fffe,COLOR00,$0000
	dc.w	$ffff,$fffe

	section	images,data_c
rock_gfx:	incbin	"rock.gfx"
tree_gfx:	incbin	"tree.gfx"
tower_gfx:	incbin	"tower.gfx"

	section	screens,bss_c
screen_a:	ds.b	SCREEN_SIZE
screen_b:	ds.b	SCREEN_SIZE
