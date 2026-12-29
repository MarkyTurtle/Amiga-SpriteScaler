; map.s - the map of the race, and the way taken on it, after a race. And what the title says about the machine
;
; The map is a picture of its own, with 32 colours (make_map.py). It is loaded over the last stage's set, whose place it takes: so the title has to load the first one again, which it mostly
; has to anyway. Nothing else goes on while it is there: this has a loop of its own, and the game's screens and copper lists just wait. What is loaded has the copper list for it too.
;
; The bike rides from place to place, two sprites one over the other, and leaves a yellow line on the road behind it. Fire ends it at any time.
;
; The only thing kept during a race is where it went, in trail.

MAP_STAYS	equ	5*50				; how long after the bike has stopped
MAP_DOT		equ	3				; pixels, each way

; in: a6 = CUSTOM. Called while stage still says how far the race got. set_loaded is -1 after it. Changes d0-d7/a0-a5
show_map:
	bsr	sound_reset
.scores:
	tst.w	scores_step			; the disk may be busy with those
	beq	.disk_free
	bsr	map_frame
	bsr	scores_disk
	bsr	disk_service
	bra	.scores
.disk_free:
	bsr	map_frame
	move.w	#$0020,DMACON(a6)		; the bike's sprites may be in what is loaded over
	lea	SPR0PTH+$20(a6),a0		; (SPR0POS: nothing left on the screen of them)
	moveq	#8-1,d0
.sprite:
	clr.w	2(a0)
	addq.l	#8,a0
	dbra	d0,.sprite
	moveq	#-1,d0
	move.w	d0,set_loaded
	move.w	d0,set_loading
	sf	colours_here
	sf	map_skip
	lea	map_place(pc),a4
	lea	set_area,a5
	movem.w	(a4),d0-d1
	move.l	a5,a0
	add.l	sp_to(a4),a0
	bsr	disk_load
.loading:
	bsr	map_frame
	bsr	disk_service
	tst.w	disk_state
	bne	.loading
	move.l	a5,a0
	add.l	sp_from(a4),a0
	move.l	a5,a1
	move.l	sp_size(a4),d0
	bsr	unpack_start
	move.l	#$7fffffff,d7
	bsr	unpack_some

	lea	set_area+MAP_COPPER+2,a0	; the pointers in its copper list count from its start
	move.l	#set_area,d1
	moveq	#13-1,d2
.pointer:
	move.w	(a0),d0
	swap	d0
	move.w	4(a0),d0
	add.l	d1,d0
	move.w	d0,4(a0)
	swap	d0
	move.w	d0,(a0)
	addq.l	#8,a0
	dbra	d2,.pointer
	move.w	stage,d0
	move.w	d0,map_stage
	lea	set_area,a5
	move.w	(a5),d0				; the bike at the start, which is place 0
	move.w	2(a5),d1
	bsr	map_place_bike
	bsr	map_frame
	move.w	#$0180,DMACON(a6)
	move.w	#0,COLOR00(a6)
	move.l	#set_area+MAP_COPPER,COP1LCH(a6)
	bsr	map_frame
	move.w	#$81a0,DMACON(a6)

	moveq	#0,d7				; d7 = which stage
.stage:
	lea	trail(pc),a0
	moveq	#0,d0
	move.b	(a0,d7.w),d0
	lsl.w	#3,d0
	lea	set_area,a4
	add.w	d0,a4				; a4 = the place on the map: x, y at the top, y below
	move.w	(a4),d2
	move.w	2(a4),d3
	tst.w	d7
	beq	.is_there
	st	map_dots
	bsr	map_ride			; along the road,
.is_there:
	move.w	4(a4),d3
	cmp.w	map_stage(pc),d7
	bne	.through
	add.w	2(a4),d3			; (the last: only half way)
	lsr.w	#1,d3
.through:
	move.w	(a4),d2
	sf	map_dots
	bsr	map_ride			; and across the picture
	addq.w	#1,d7
	cmp.w	map_stage(pc),d7
	ble	.stage
	move.w	#MAP_STAYS,d6
.stay:
	bsr	map_frame
	bsr	map_fire
	bne	.over
	subq.w	#1,d6
	bne	.stay

.over:
	st	fire_held
	bsr	map_frame
	move.w	#$01a0,DMACON(a6)		; as display_on left it
	move.w	#0,COLOR00(a6)
	move.w	#SCREEN_MOD,BPL1MOD(a6)
	move.l	#$003000d0,DDFSTRT(a6)
	move.l	palette_at,a0
	lea	COLOR00+2(a6),a1
	moveq	#7-1,d0
.palette:
	move.w	(a0)+,(a1)+
	dbra	d0,.palette
	move.l	#copper_first,COP1LCH(a6)
	bsr	map_frame
	move.w	#$81a0,DMACON(a6)
	clr.w	vblanks_late
	rts

; to column d2, line d3, by no more than a line or two columns each time. If fire is pressed it is there at once. Changes d0-d6/a0-a3
map_ride:
	movem.w	d2-d3,-(sp)
	movem.w	map_x(pc),d0-d1
	ext.l	d0
	ext.l	d1
	sub.w	d0,d2
	sub.w	d1,d3
	move.w	d2,d6
	bpl	.right
	neg.w	d6
.right:
	lsr.w	#1,d6
	cmp.w	d3,d6
	bge	.enough
	move.w	d3,d6				; d6 = steps
.enough:
	tst.w	d6
	beq	.done
	ext.l	d2
	ext.l	d3
	asl.l	#8,d0				; all in 1/256
	asl.l	#8,d1
	asl.l	#8,d2
	asl.l	#8,d3
	divs	d6,d2
	divs	d6,d3
	move.l	d0,a0				; a0, a1 = where,
	move.l	d1,a1
	move.w	d2,a2				; a2, a3 = and how far each time
	move.w	d3,a3
.step:
	add.l	a2,a0
	add.l	a3,a1
	movem.l	a0-a3,-(sp)
	tst.b	map_skip
	bne	.no_wait
	bsr	map_frame
	bsr	map_fire
	sne	map_skip
.no_wait:
	movem.l	(sp),d0-d1
	asr.l	#8,d0
	asr.l	#8,d1
	movem.w	d0-d1,map_x
	tst.b	map_dots
	beq	.no_dot
	bsr	map_dot
.no_dot:
	movem.w	map_x(pc),d0-d1
	bsr	map_place_bike
	movem.l	(sp)+,a0-a3
	subq.w	#1,d6
	bne	.step
.done:
	movem.w	(sp)+,d0-d1			; exactly there
	bra	map_place_bike

; the yellow line, at map_x and map_y: colour 3 of 32. Changes d0-d4/a0
map_dot:
	movem.w	map_x(pc),d0-d1
	subq.w	#MAP_DOT/2,d0
	mulu	#MAP_LINE,d1
	lea	set_area+MAP_PLANES,a0
	add.l	d1,a0
	moveq	#15,d1
	and.w	d0,d1
	lsr.w	#4,d0
	add.w	d0,d0
	add.w	d0,a0
	move.l	#((1<<MAP_DOT)-1)<<(32-MAP_DOT),d2
	lsr.l	d1,d2
	move.l	d2,d3
	not.l	d3
	moveq	#MAP_DOT-1,d4
.line:
	or.l	d2,(a0)
	or.l	d2,40(a0)
	and.l	d3,80(a0)
	and.l	d3,120(a0)
	and.l	d3,160(a0)
	lea	MAP_LINE(a0),a0
	dbra	d4,.line
	rts

; the bike's sprites. in: d0.w, d1.w = the column of its middle, the line its wheels are on. Changes d0-d4/a2
map_place_bike:
	movem.w	d0-d1,map_x
	lea	set_area+MAP_BIKE,a2
	bsr	.one
	movem.w	map_x(pc),d0-d1
	lea	set_area+MAP_BIKE+MAP_SPRITE,a2
.one:
	subq.w	#8,d0
	add.w	#$2c-MAP_LINES+4,d1
	moveq	#MAP_LINES,d2
	bra	sprite_control

; wait for the next frame. Changes d0
map_frame:
	move.w	vblank_count,d0
.wait:
	cmp.w	vblank_count,d0
	beq	.wait
	rts
; has fire been pressed? out: Z not set if so. Changes d0-d3
map_fire:
	bsr	read_joystick
	move.b	fire_held,d3
	move.b	d2,fire_held
	not.b	d3
	and.b	d3,d2
	rts

map_place:
	MAP_PLACE
map_x:		dc.w	0
map_y:		dc.w	0
map_stage:	dc.w	0				; how far he got
trail:		ds.b	STAGES+1			; the places the race went to, stage by stage. The first is always place 0
map_dots:	dc.b	0				; does the bike leave a line?
map_skip:	dc.b	0
	even

; what the title says about the machine: its processor, its chips if they are AGA, and its chip memory, with a + if there is memory of another kind. Changes d0-d1/a0-a1
name_machine:
	move.b	processor,d1
	moveq	#'0',d0
	btst	#0,d1
	beq	.known
	moveq	#'1',d0
	btst	#1,d1
	beq	.known
	moveq	#'2',d0
	btst	#2,d1
	beq	.known
	moveq	#'3',d0
	btst	#3,d1
	beq	.known
	moveq	#'4',d0
	tst.b	d1
	bpl	.known
	moveq	#'6',d0
.known:
	lea	text_machine(pc),a0
	move.b	d0,3(a0)
	addq.l	#6,a0
	move.l	chip_memory,d1
	moveq	#19,d0
	lsr.l	d0,d1				; in half megabytes: 1 to 4
	subq.w	#1,d1
	and.w	#3,d1
	lsl.w	#2,d1
	lea	.sizes(pc,d1.w),a1
	tst.b	aga
	beq	.older
	move.l	#'AGA ',(a0)+
	move.w	(a1),(a0)
	rts
.older:
	move.l	(a1),(a0)+
	tst.l	other_memory+4
	beq	.no_other
	move.b	#'+',(a0)
.no_other:
	rts
.sizes:	dc.b	'512K1M  1M  2M  '
text_machine:	dc.b	'68000 512K  '
