; map.s - the way taken, after a race: a row for each stage with the places it could have gone to
;
; It is another page of the title, in the sprites and the rows of the high scores (panel.s), and comes before those. The places that the race went to are in bright letters,
; the others in dark ones, and the row where it ended blinks. After a while it goes on by itself; fire goes on to entering a name, or starts a race if there is none to enter.
;
; The only thing kept during a race is where it went, in trail. What each fork had to offer is worked out again from that.

MAP_TIME	equ	7*50
DIM		equ	$80				; added to a letter: a dark one

; a race is over. Called while stage and trail still say how far it got. Changes stage, visited, next_place, d0-d6/a0-a2
make_map:
	move.w	stage,map_stage
	lea	map_text(pc),a1
	lea	map_ends(pc),a0
	moveq	#12-1,d0
	bsr	.copy				; the first,
	lea	map_text+5*12(pc),a1
	moveq	#24-1,d0
	bsr	.copy				; and the last two
	move.w	#1,visited
	moveq	#0,d4				; d4 = which fork
	lea	map_text+12(pc),a2
.fork:
	move.w	d4,stage
	moveq	#0,d0
	bsr	choose_place
	move.w	next_place,d5
	moveq	#1,d0
	bsr	choose_place
	move.w	next_place,d6
	moveq	#-1,d3				; where did he go?
	cmp.w	map_stage(pc),d4
	bge	.not_there
	lea	trail+1(pc),a0
	moveq	#0,d3
	move.b	(a0,d4.w),d3
	move.w	visited,d0
	bset	d3,d0
	move.w	d0,visited
.not_there:
	lea	names_left-8,a0
	move.w	d5,d0
	bsr	.name
	lea	names_right-8,a0
	move.w	d6,d0
	bsr	.name
	addq.w	#1,d4
	cmp.w	#FORKS,d4
	bne	.fork
	lea	map_text+5*12(pc),a1
	moveq	#5,d0
	bsr	.reached
	lea	map_text+6*12(pc),a1
	moveq	#6,d0
.reached:					; dark, if he did not get to stage d0
	cmp.w	map_stage(pc),d0
	ble	.bright
	moveq	#12-1,d0
.darker:
	or.b	#DIM,(a1)+
	dbra	d0,.darker
.bright:
	rts
.name:						; of place d0, dark if that is not d3
	moveq	#0,d1
	cmp.w	d3,d0
	beq	.this_way
	move.w	#DIM,d1
.this_way:
	lsl.w	#3,d0
	add.w	d0,a0
	moveq	#6-1,d0
.letter:
	move.b	(a0)+,d2
	or.b	d1,d2
	move.b	d2,(a2)+
	dbra	d0,.letter
	rts
.copy:
	move.b	(a0)+,(a1)+
	dbra	d0,.copy
	rts

; one row of it each time. Changes d0-d7/a0-a3
show_map:
	move.w	map_turn(pc),d0
	addq.w	#1,d0
	cmp.w	#TITLE_ROWS,d0
	blt	.turn
	moveq	#0,d0
.turn:
	move.w	d0,map_turn
	move.w	d0,d1
	mulu	#12,d1
	lea	map_text(pc),a0
	add.w	d1,a0
	bra	title_print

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

map_ends:	dc.b	'   MEADOW   ','   BEACH    ','   FINISH   '
map_text:	ds.b	TITLE_ROWS*12
trail:		dc.b	0				; the places the race went to, stage by stage
		ds.b	STAGES
title_map:	dc.b	0				; not 0: the page of the title is this one
	even
map_stage:	dc.w	0				; how far he got
map_turn:	dc.w	0
