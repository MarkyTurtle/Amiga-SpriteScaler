; fork.s - a fork in the road near the end of the first three stages: each way leads to another stage
;
; The road that goes straight on is in the back playfield as always. The other is drawn on the front one, which has little else on it there: nothing stands
; beside the road from the fork on. On flat ground a straight road is a triangle on the screen, so for each line it is enough to know where its middle is. That
; moves by the same amount from line to line.
;
; To look like one piece of tarmac, the second road is cut off along the edge of the first, over its kerb. Its own kerb begins
; where it comes out beyond that. And its tarmac is a colour that the copper changes on every line, to what the first road has there: so the
; stripes and the haze are the same. That is colour 3, in every palette a grey or brown not far from tarmac, so what else is drawn with it hardly changes. Its kerbs are
; colour 4, which is always pale, and the red of colour 7; or the blue of colour 2, in the snow.
;
; At the fork the player is on one road or the other. If it is the second, the two change places: the back playfield becomes the road taken, seen at an
; angle, and the one left behind is drawn on the front. At that moment they look just the same. Then the view turns until the road taken is straight ahead.
;
; At distance z past the fork, the middle of the second road is z / 2 from that of the first. So at the horizon it is always 128 pixels to the side.

FORKS		equ	3				; stages that have one
FORK_SEEN	equ	4200				; it can be seen from this far away,
FORK_GONE	equ	2000				; and the other road until this far beyond
FORK_TURN	equ	1536				; how far it takes for the view to turn
FORK_WIDE	equ	128				; pixels between the two at the horizon
FORK_TAKE	equ	45				; who is further to that side takes the second road
FORK_OPEN	equ	500				; so near to the fork there is tarmac everywhere
FORK_CUT	equ	FORK_WIDE*ROAD_HEIGHT/130	; how far the turn moves the road where the bike is
FORK_SIGN	equ	640				; a sign stands between the two, this far beyond the fork,
FORK_SIGN_X	equ	160				; and this far from the middle of each
SNOW		equ	2				; place
FIRST_ROW	equ	4				; lines below the horizon
ROAD_LEFT	equ	512-SCREEN_W/2			; fl_left, looking straight ahead

; no fork, and the usual view. Changes d0
fork_reset:
	tst.w	fork_on
	beq.s	.none
	move.w	#4,fork_ending
.none:
	clr.w	fork_on
	sf	fork_passed
	clr.w	fork_taken
	clr.w	fork_turned
	clr.l	fork_cut
	sf	fork_open
	sf	names_shown
	move.w	#SCREEN_W/2,centre_x
	move.w	#ROAD_LEFT,road_floor+fl_left
	rts

; which stage comes next? in: d0.w = 0: the first place that has not been visited, 1: the second. out: next_place. Changes d0-d2
choose_place:
	move.w	stage,d1
	addq.w	#1,d1
	cmp.w	#5,d1				; the beach, the finish, and what is beyond that are always the same
	bge.s	.chosen
	move.w	visited,d2
	moveq	#0,d1
.next:
	addq.w	#1,d1
	btst	d1,d2
	bne.s	.next
	subq.w	#1,d0
	bpl.s	.next
.chosen:
	move.w	d1,next_place
	rts

; how far away is the fork, and which way does the player go? Called when travelled is up to date. Changes d0-d3/a0-a1
fork_update:
	cmp.w	#PHASE_RACE,phase
	blt	.no_fork
	move.l	checkpoint,d3
	sub.l	#QUIET,d3
	sub.l	travelled,d3
	move.l	d3,fork_z			; d3 = distance to it
	bgt.s	.choice_done
	tst.b	fork_passed
	bne.s	.choice_done
	st	fork_passed
	moveq	#0,d0
	tst.w	fork_on
	beq.s	.straight_on
	move.w	camera_x,d1
	muls	fork_side,d1
	cmp.w	#FORK_TAKE,d1
	ble.s	.straight_on
	bsr	take_fork
	moveq	#1,d0
.straight_on:
	bsr	choose_place
.choice_done:
	tst.w	fork_on
	bne.s	.on
	cmp.w	#FORKS,stage
	bge	.done
	cmp.l	#FORK_SEEN,d3
	bgt	.done
	cmp.l	#-FORK_GONE,d3
	ble	.done
	move.w	stage,d0
	add.w	d0,d0
	lea	fork_sides(pc),a0
	move.w	(a0,d0.w),d0
	move.w	d0,fork_side
	move.w	d0,front_side
	move.w	#1,fork_on
	clr.w	fork_ending
	bsr	name_places
	lea	set_area+set_colours+sc_road+FAR_ROWS*FAR_COLOURS,a0
	moveq	#7,d1				; the kerbs' colour
	cmp.w	#SNOW,place
	bne.s	.red_kerbs
	moveq	#2,d1
.red_kerbs:
	move.w	d1,kerb_colour
	add.w	d1,d1
	lea	COLOR00(a6),a1
	move.w	2(a0),(a1,d1.w)
	move.w	8+6(a0),COLOR00+4*2(a6)
.on:
	cmp.l	#-FORK_GONE,d3
	bgt.s	.view
	bsr	lost_rivals
	move.w	fork_turned,-(sp)
	bsr	fork_reset
	move.w	(sp)+,d0
	add.w	d0,turned_before
	st	fork_passed
	bra	.done

.view:
	tst.w	fork_taken
	beq	.turned
	move.l	d3,d0
	neg.l	d0				; how far through the turn, 0 to 256: slowly at first and at the end
	cmp.w	#FORK_TURN,d0
	blt.s	.turning
	move.w	#FORK_TURN,d0
.turning:
	ext.l	d0
	divu	#FORK_TURN/256,d0
	cmp.w	#128,d0
	bge.s	.second_half
	mulu	d0,d0
	lsr.l	#7,d0
	bra.s	.eased
.second_half:
	sub.w	#256,d0
	muls	d0,d0
	lsr.l	#7,d0
	neg.w	d0
	add.w	#256,d0
.eased:
	move.w	d0,d1
	mulu	#FORK_WIDE,d0
	lsr.l	#8,d0
	muls	fork_side,d0			; d0 = pixels turned
	move.w	d0,fork_turned
	move.w	fork_side,d2
	muls	#FORK_WIDE,d2
	sub.w	d0,d2				; d2 = still to go
	move.w	#SCREEN_W/2,d0
	add.w	d2,d0
	move.w	d0,centre_x
	move.w	#ROAD_LEFT,d0
	sub.w	d2,d0
	move.w	d0,road_floor+fl_left
	mulu	#FORK_CUT,d1			; the road turns under the bike, which goes on as it was
	muls	fork_side,d1
	move.l	d1,d0
	sub.l	fork_cut,d0			; d0 = by how much this time, in 1/256
	move.l	d1,fork_cut
	tst.w	crash
	bne.s	.turned
	sub.l	d0,across
	move.l	across,d0
	asr.l	#8,d0
	move.w	d0,camera_x
.turned:
	move.l	d3,d0				; is there tarmac everywhere?
	bpl.s	.ahead
	neg.l	d0
.ahead:
	cmp.l	#FORK_OPEN,d0
	slt	fork_open
	tst.l	d3
	sgt	names_shown
.done:
	rts
.no_fork:
	tst.w	fork_on
	bne	fork_reset
	rts

; how far from the middle of the road is the bike? Called after fork_update. out: road_x. Changes d0-d1
find_road_x:
	moveq	#0,d0
	tst.b	fork_open
	bne.s	.found
	move.w	camera_x,d0
	tst.w	fork_taken
	beq.s	.found
	move.w	fork_side,d1			; not there yet, while the view turns
	muls	#FORK_CUT,d1
	sub.w	d1,d0
	move.l	fork_cut,d1
	asr.l	#8,d1
	add.w	d1,d0
.found:
	move.w	d0,road_x
	rts

; the two roads change places. Changes d0-d1/a0-a1
take_fork:
	move.w	#1,fork_taken
	neg.w	front_side
	lea	rivals,a0			; and so do the rivals that are beyond the fork
	lea	rival_other+RIVALS*2(pc),a1
	moveq	#RIVALS-1,d0
.rival:
	subq.l	#2,a1
	tst.l	(a0)
	ble.s	.behind
	eor.w	#1,(a1)
.behind:
	lea	RIVAL(a0),a0
	dbra	d0,.rival
	rts

; those that went the other way will not be seen again: they join in further ahead. Changes d0/a0-a1
lost_rivals:
	lea	rivals,a0
	lea	rival_other+RIVALS*2(pc),a1
	moveq	#RIVALS-1,d0
.rival:
	tst.w	-(a1)
	beq.s	.same_road
	clr.w	(a1)
	move.l	#FAR_AHEAD*256,(a0)
	move.w	#1,rv_ahead(a0)
.same_road:
	lea	RIVAL(a0),a0
	dbra	d0,.rival
	rts

; every other rival takes the second road. Called after rivals_update. Changes d0-d3/d7/a0/a2-a3
fork_rivals:
	tst.w	fork_on
	beq.s	.done
	lea	rivals,a2
	lea	objects+OBJECT*(SCENERY+FLAGS),a3
	lea	rival_other+RIVALS*2(pc),a0
	move.l	fork_z,d2
	moveq	#RIVALS-1,d7
.rival:
	subq.l	#2,a0
	move.l	(a2),d0
	asr.l	#8,d0
	sub.l	d2,d0				; d0 = how far beyond the fork it is
	tst.b	fork_passed			; from when the player is there, it stays on the road it is on
	bne.s	.decided
	clr.w	(a0)
	tst.l	d0
	ble.s	.next
	btst	#0,d7
	beq.s	.next
	move.w	#1,(a0)
.decided:
	tst.w	(a0)
	beq.s	.next
	tst.l	d0
	ble.s	.next
	muls	front_side,d0
	asr.l	#1,d0
	add.w	d0,ob_x(a3)
.next:
	lea	RIVAL(a2),a2
	lea	OBJECT(a3),a3
	dbra	d7,.rival
.done:
	rts
rival_other:	dcb.w	RIVALS,0		; not 0: on the road that the player is not on. The last rival comes first, as in rivals_touch

; a sign where the two part. in: a0 = OBJECT, a1 = its place in hit_half, d7.w = objects left. All are moved on if there is one. Changes d0-d1
place_fork_sign:
	tst.w	fork_on
	beq.s	.done
	move.l	fork_z,d0
	add.l	#FORK_SIGN,d0
	cmp.l	#Z_GONE,d0
	blt.s	.done
	cmp.l	#Z_FAR,d0
	bge.s	.done
	add.w	d4,d0
	move.w	d0,ob_z(a0)
	moveq	#FORK_SIGN_X/2,d1
	add.w	d1,d1
	muls	front_side,d1
	move.w	d1,ob_x(a0)
	move.l	#chevron_right_ladder,ob_ladder(a0)
	tst.w	fork_side
	bpl.s	.right
	move.l	#chevron_left_ladder,ob_ladder(a0)
.right:
	tst.w	fork_taken			; (while the view turns, it is not quite where it seems)
	bne.s	.no_hit
	move.w	#SIGN_HALF,(a1)
.no_hit:
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	subq.w	#1,d7
.done:
	rts

; --- drawing

; the first and last word of a part of a line, and their masks. in: d0.w = first pixel, d1.w = the one after the last, more than d0, 0 to SCREEN_W, a4 = first_masks.
; out: d2.w = first word, * 2, d4.w = words beyond that, d3.w and d1.w = masks. Changes d0
WORDS_OF	macro
	move.w	d0,d2
	lsr.w	#4,d2
	moveq	#15,d3
	and.w	d0,d3
	add.w	d3,d3
	move.w	(a4,d3.w),d3
	subq.w	#1,d1
	move.w	d1,d4
	lsr.w	#4,d4
	moveq	#15,d0
	and.w	d0,d1
	add.w	d1,d1
	move.w	last_masks-first_masks(a4,d1.w),d1
	cmp.w	least_word(pc),d2
	bge.s	.not_least\@
	move.w	d2,least_word
.not_least\@:
	cmp.w	most_word(pc),d4
	ble.s	.not_most\@
	move.w	d4,most_word
.not_most\@:
	sub.w	d2,d4
	add.w	d2,d2
	endm

; the short part that is kerb, in one plane. in: d0-d1/a1/a4 as above, kerb_plane. Changes d0-d4/a0
fill_kerb:
	WORDS_OF
	move.l	a1,a0
	add.w	kerb_plane(pc),a0
	add.w	d2,a0
	tst.w	d4
	beq.s	.one_word
	or.w	d3,(a0)+
	subq.w	#1,d4
	beq.s	.last
	moveq	#-1,d0
	subq.w	#1,d4
.word:
	move.w	d0,(a0)+
	dbra	d4,.word
.last:
	or.w	d1,(a0)
	rts
.one_word:
	and.w	d1,d3
	or.w	d3,(a0)
	rts

; the wide part, in the first two planes: tarmac, or the red kerbs as well. The same. Changes a6 too
FILL_WIDE	macro
	cmp.w	d0,d1
	ble	.done\@
	st	row_used
	WORDS_OF
	lea	(a1,d2.w),a0
	lea	PLANE_ROW(a0),a6
	tst.w	d4
	bne.s	.wide\@
	and.w	d1,d3
	or.w	d3,(a0)
	or.w	d3,(a6)
	bra.s	.done\@
.wide\@:
	or.w	d3,(a0)+
	or.w	d3,(a6)+
	moveq	#-1,d0
	subq.w	#1,d4				; d4 = words between the first and the last
	lsr.w	#1,d4
	bcc.s	.even\@
	move.w	d0,(a0)+
	move.w	d0,(a6)+
.even\@:
	neg.w	d4
	add.w	#(SCREEN_WORDS-2)/2,d4
	add.w	d4,d4
	add.w	d4,d4
	jmp	.longs\@(pc,d4.w)
.longs\@:
	rept	(SCREEN_WORDS-2)/2
	move.l	d0,(a0)+
	move.l	d0,(a6)+
	endr
	or.w	d1,(a0)
	or.w	d1,(a6)
.done\@:
	endm

; all the lines of the second road. \1 = 1: it is on the right of the first, -1: on the left. In each, first what is in two planes, then the kerbs
; in: a1 = first line, a2 = road_widths, a3 and a5 = steps, a4 = first_masks, d5 = row * 4, d6 and d7 = the middles. out: d5
ROAD_LINES	macro
.row\@:
	sf	row_used
	move.w	(a2)+,d2			; half the tarmac,
	move.w	(a2)+,d3			; and with the kerb
	move.l	d6,d4
	swap	d4				; d4 = middle
	move.l	d7,d1
	swap	d1				; d1 = where the first road ends,
	ifgt	\1
	add.w	d2,d1
	subq.w	#2,d1				; or a little before, so that no gap is left
	bpl.s	.edge\@
	moveq	#0,d1
.edge\@:
	else
	sub.w	d2,d1
	addq.w	#2,d1
	cmp.w	#SCREEN_W,d1
	ble.s	.edge\@
	move.w	#SCREEN_W,d1
.edge\@:
	endc
	move.w	d1,free_edge
	move.w	d4,d0
	sub.w	d2,d0
	move.w	d0,tarmac_left
	add.w	d4,d2
	move.w	d2,tarmac_right
	move.w	d4,d0
	sub.w	d3,d0
	move.w	d0,kerb_left
	add.w	d4,d3
	move.w	d3,kerb_right

	move.w	#2*PLANE_ROW,kerb_plane
	lea	road_rows,a0
	move.w	(a0,d5.w),d4
	add.w	camera_z,d4
	tst.b	d4				; bit 7 is the band
	bmi.s	.tarmac_only\@
	cmp.w	#2,kerb_colour
	beq.s	.blue\@
	move.w	d3,d2				; colours 3 and 7 differ only in the third plane, so the kerbs can be in the same part
	bra.s	.both\@
.blue\@:
	move.w	#PLANE_ROW,kerb_plane
.tarmac_only\@:
	move.w	tarmac_left(pc),d0
.both\@:
	ifgt	\1
	cmp.w	d1,d0
	bge.s	.from\@
	move.w	d1,d0
.from\@:
	move.w	d2,d1
	cmp.w	#SCREEN_W,d1
	ble.s	.to\@
	move.w	#SCREEN_W,d1
.to\@:
	else
	tst.w	d0
	bpl.s	.from\@
	moveq	#0,d0
.from\@:
	cmp.w	d1,d2
	bge.s	.to\@
	move.w	d2,d1
.to\@:
	endc
	FILL_WIDE

	move.w	kerb_left(pc),d0
	move.w	tarmac_left(pc),d1
	KERB_PART	\1
	move.w	tarmac_right(pc),d0
	move.w	kerb_right(pc),d1
	KERB_PART	\1

	tst.b	row_used			; once it is off the screen, or all in the first road, it stays so
	beq	.finished
	add.l	a5,d6
	add.l	a3,d7
	lea	SCREEN_ROW(a1),a1
	addq.w	#4,d5
	cmp.w	#(SCREEN_H-HORIZON)*4,d5
	blt	.row\@
	bra	.finished
	endm
; as much of a kerb as can be seen. in: d0.w and d1.w = from where to where
KERB_PART	macro
	move.w	free_edge(pc),d2
	ifgt	\1
	addq.w	#2,d2
	cmp.w	d2,d0
	bge.s	.from\@
	move.w	d2,d0
.from\@:
	cmp.w	#SCREEN_W,d1
	ble.s	.to\@
	move.w	#SCREEN_W,d1
.to\@:
	else
	subq.w	#2,d2
	tst.w	d0
	bpl.s	.from\@
	moveq	#0,d0
.from\@:
	cmp.w	d2,d1
	ble.s	.to\@
	move.w	d2,d1
.to\@:
	endc
	cmp.w	d0,d1
	ble.s	.none\@
	st	row_used
	bsr	fill_kerb
.none\@:
	endm

; the second road, before anything else is drawn. in: a1 = screen buffer, a4 = its clear list. The blitter must have finished. out: a4 moved on. Changes d0-d7/a0/a2-a3/a5
draw_second_road:
	tst.w	fork_on
	beq	.none
	movem.l	a1/a4/a6,-(sp)
	lea	first_masks(pc),a4
	move.w	#SCREEN_WORDS,least_word
	move.w	#-1,most_word
	move.w	camera_x,d1
	move.w	d1,d7
	neg.w	d7
	muls	#65536/ROAD_HEIGHT,d7
	move.l	d7,a3				; a3 = the first road's middle moves by this much a line, 16.16,
	move.w	front_side,d0
	move.w	fork_z+2,d2
	muls	d0,d2
	asr.l	#1,d2
	add.w	d1,d2
	neg.w	d2
	muls	#65536/ROAD_HEIGHT,d2
	move.l	d2,a5				; a5 = and the second's by this much
	muls	#FORK_WIDE,d0
	add.w	centre_x,d0
	swap	d0
	clr.w	d0
	move.l	d2,d6
	asr.l	#1,d6
	add.l	d0,d6				; d6 = the second's middle
	moveq	#0,d0
	move.w	centre_x,d0
	swap	d0
	asr.l	#1,d7
	add.l	d0,d7				; d7 = the first's
	move.l	a5,d0
	asl.l	#2,d0
	add.l	d0,d6				; (FIRST_ROW)
	move.l	a3,d0
	asl.l	#2,d0
	add.l	d0,d7
	add.l	#(HORIZON+FIRST_ROW)*SCREEN_ROW+GUARD_WORDS*2,a1
	lea	road_widths(pc),a2
	moveq	#FIRST_ROW*4,d5			; d5 = row, * 4
	tst.w	front_side
	bmi	.on_the_left
	ROAD_LINES	1
.on_the_left:
	ROAD_LINES	-1
.finished:
	movem.l	(sp)+,a1/a4/a6
	move.w	most_word(pc),d0		; what to clear before this buffer is used again
	bmi.s	.none
	move.w	least_word(pc),d1
	sub.w	d1,d0
	addq.w	#1,d0				; d0 = words
	lea	(HORIZON+FIRST_ROW)*SCREEN_ROW+GUARD_WORDS*2(a1),a0
	add.w	d1,d1
	add.w	d1,a0
	move.l	a0,(a4)+
	move.w	#PLANE_ROW,d1
	sub.w	d0,d1
	sub.w	d0,d1
	move.w	d1,(a4)+
	lsr.w	#2,d5				; lines
	subq.w	#FIRST_ROW,d5
	mulu	#PLANES*64,d5
	add.w	d0,d5
	move.w	d5,(a4)+
.none:
	rts

first_masks:
	rept	16
	dc.w	$ffff>>REPTN
	endr
last_masks:
	rept	16
	dc.w	($ffff<<(15-REPTN))&$ffff
	endr
; for each line, half the width of the tarmac, and with its kerb
road_widths:
	rept	SCREEN_H-HORIZON-FIRST_ROW
	dc.w	(125*(2*(REPTN+FIRST_ROW)+1)+ROAD_HEIGHT)/(2*ROAD_HEIGHT),(ROAD_EDGE*(2*(REPTN+FIRST_ROW)+1)+ROAD_HEIGHT)/(2*ROAD_HEIGHT)
	endr
least_word:	dc.w	0
most_word:	dc.w	0
tarmac_left:	dc.w	0				; the second road on this line
tarmac_right:	dc.w	0
kerb_left:	dc.w	0
kerb_right:	dc.w	0
free_edge:	dc.w	0				; where the first road ends, but for 2 pixels
kerb_plane:	dc.w	0				; bytes from the first plane to the one that makes the kerbs
row_used:	dc.w	0

; give colour 3 the first road's tarmac on every line of a copper list, or stop doing so. Called after update_floor. in: a6 = CUSTOM. Changes d0-d2/a0-a1
second_road_colour:
	move.l	back_copper,a0
	add.w	#copper_head_end-copper_head,a0
	tst.w	fork_on
	beq.s	.off
	tst.w	SECOND_SHOWN(a0)
	bne.s	.ready
	move.w	#COLOR00+3*2,d2
	bsr	.all_lines
	move.w	#1,SECOND_SHOWN(a0)
.ready:
	move.w	#(HORIZON-FLOOR_FIRST+FIRST_ROW)*FLOOR_COPPER,d0
	add.w	d0,a0
	moveq	#(FLOOR_LINES-(HORIZON-FLOOR_FIRST+FIRST_ROW))/8-1,d1
.eight:
	rept	8
	move.w	fc_colour10+2(a0),fc_second+2(a0)
	lea	FLOOR_COPPER(a0),a0
	endr
	dbra	d1,.eight
	rept	(FLOOR_LINES-(HORIZON-FLOOR_FIRST+FIRST_ROW))&7
	move.w	fc_colour10+2(a0),fc_second+2(a0)
	lea	FLOOR_COPPER(a0),a0
	endr
	rts
.off:
	tst.w	SECOND_SHOWN(a0)
	beq.s	.is_off
	move.w	#$1fe,d2			; which does nothing
	bsr.s	.all_lines
	clr.w	SECOND_SHOWN(a0)
.is_off:
	tst.w	fork_ending			; until no list with it is shown any more
	beq.s	.done
	subq.w	#1,fork_ending
	move.l	palette_at,a1
	move.w	(2-1)*2(a1),COLOR00+2*2(a6)
	move.w	(3-1)*2(a1),COLOR00+3*2(a6)
	move.w	(4-1)*2(a1),COLOR00+4*2(a6)
	move.w	(7-1)*2(a1),COLOR00+7*2(a6)
.done:
	rts
.all_lines:
	lea	(HORIZON-FLOOR_FIRST+FIRST_ROW)*FLOOR_COPPER(a0),a1
	move.w	#FLOOR_LINES-(HORIZON-FLOOR_FIRST+FIRST_ROW)-1,d0
.line:
	move.w	d2,fc_second(a1)
	lea	FLOOR_COPPER(a1),a1
	dbra	d0,.line
	rts

; --- where the roads lead, in the top panel

; Changes d0-d2/a0
name_places:
	moveq	#0,d0
	bsr	choose_place
	move.w	next_place,-(sp)
	moveq	#1,d0
	bsr	choose_place
	move.w	next_place,d0
	move.w	(sp)+,d1
	tst.w	fork_side
	bpl.s	.right
	exg	d0,d1
.right:
	subq.w	#1,d1
	lsl.w	#3,d1
	lea	names_left(pc,d1.w),a0
	move.l	a0,name_left
	subq.w	#1,d0
	lsl.w	#3,d0
	lea	names_right(pc,d0.w),a0
	move.l	a0,name_right
	rts
names_left:
	dc.b	'DESERT',0,0,'SNOW  ',0,0,'NIGHT ',0,0,'CITY  ',0,0
names_right:
	dc.b	'DESERT',0,0,'  SNOW',0,0,' NIGHT',0,0,'  CITY',0,0
	even
name_left:	dc.l	names_left
name_right:	dc.l	names_right

fork_sides:	dc.w	1,-1,1				; of the second road, in each stage: 1 = right
fork_on:	dc.w	0
kerb_colour:	dc.w	7
fork_side:	dc.w	1
front_side:	dc.w	1				; where the road on the front playfield is, from the one on the back
fork_z:		dc.l	0				; distance to the fork, negative beyond it
fork_taken:	dc.w	0
fork_turned:	dc.w	0				; pixels that the view has turned to the right since the fork,
turned_before:	dc.w	0				; and at those before
fork_cut:	dc.l	0				; how far the bike has been moved, in 1/256
fork_ending:	dc.w	0				; for so many updates more the colours have to be put back
visited:	dc.w	1				; a bit for each place
next_place:	dc.w	1
road_x:		dc.w	0				; camera_x, but for near a fork
fork_passed:	dc.b	0				; or where there is none, the place where it would be
fork_open:	dc.b	0
names_shown:	dc.b	0
	even
