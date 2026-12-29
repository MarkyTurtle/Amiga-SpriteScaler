; fork.s - a fork in the road near the end of the first four stages: each way leads to another stage
;
; There are two kinds, and fork_kinds says which each stage has. In a split the road opens down the middle, and both halves bend away, one to each side. At a
; branch the road goes straight on, and a second one leaves it, to the left or to the right.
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
; A branch. At the fork the player is on one road or the other. If it is the second, the two change places: the back playfield becomes the road taken, seen at an
; angle, and the one left behind is drawn on the front. At that moment they look just the same. Then the view turns until the road taken is straight ahead.
;
; At distance z past the fork, the middle of the second road is z / 2 from that of the first. So at the horizon it is always 128 pixels to the side.
;
; A split. From the fork on, one road has the bend SPLIT_BEND and the other -SPLIT_BEND. So at a distance d beyond it they are SPLIT_BEND * d * d / 2^24 to each
; side of straight ahead. With z = the distance from the player, and f that to the fork, d = z - f, which makes it
;	SPLIT_BEND / 65536 * (z - 2 * f + f * f / z)
; pixels on the screen. The first part is a table, the second is the same for all lines, and as 1 / z goes with the line number the third changes by the same amount from line to
; line: so no line needs a multiplication. The back playfield's rows beyond the fork are moved by that much too. Once the player is past the fork, the road he is on
; is simply one with a bend: the track is straight there, and split_bend is added to it. The other one, seen from there, is
;	SPLIT_BEND / 65536 * (z + 4 * p + 2 * p * p / z)
; to the other side, where p is how far he has gone since. There are no lane lines from the fork to SPLIT_LANES beyond it, as only one of the roads could have them.

FORKS		equ	4				; stages that have one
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
SPLIT		equ	0				; in fork_kinds. 1: a branch to the right, -1: to the left
SPLIT_BEND	equ	3200				; a multiple of ROAD_HEIGHT
SPLIT_SEEN	equ	4000
SPLIT_LANES	equ	1200
SPLIT_GONE	equ	1250
SPLIT_HOLD	equ	1600				; how long the bend goes on,
SPLIT_EASE	equ	1500				; and how long it takes to become straight again
SPLIT_SIGN	equ	1000				; where the signs are, beyond the fork
SPLIT_SIGN_X	equ	(SPLIT_BEND*(SPLIT_SIGN*SPLIT_SIGN/256))/65536
ALL_ROWS	equ	SCREEN_H-HORIZON
FIRST_ROW	equ	4				; lines below the horizon
ROAD_LEFT	equ	512-SCREEN_W/2			; fl_left, looking straight ahead

; no fork, and the usual view. Changes d0/a0
fork_reset:
	tst.w	fork_on
	beq.s	.none
	move.w	#4,fork_ending
.none:
	clr.w	fork_on
	tst.w	split_shown
	beq.s	.no_split
	clr.w	split_shown
	bsr	colours_changed			; every line needs its lane line's colour again
.no_split:
	sf	fork_passed
	clr.w	fork_taken
	clr.w	fork_turned
	clr.l	fork_cut
	sf	fork_open
	sf	names_shown
	move.w	#SCREEN_W/2,centre_x
	move.w	#ROAD_LEFT,road_floor+fl_left
	rts

; which stage comes next? in: d0.w = 0: the first in this fork's part of place_order that has not been visited, 1: the second. out: next_place. Changes d0-d2/a0
choose_place:
	move.w	stage,d1
	addq.w	#1,d1
	cmp.w	#5,d1				; the beach, the finish, and what is beyond that are always the same
	bge.s	.always
	move.w	stage,d1
	mulu	#CHOICES*2,d1
	lea	place_order(pc),a0
	add.w	d1,a0
	move.w	visited,d2
.next:
	move.w	(a0)+,d1
	btst	d1,d2
	bne.s	.next
	subq.w	#1,d0
	bpl.s	.next
	bra.s	.chosen
.always:
	cmp.w	#STAGES,d1			; beyond the finish: see track_starts
	bne.s	.chosen
	moveq	#PLACES,d1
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
	tst.w	split_shown
	beq.s	.branch
	moveq	#1,d1				; left or right half?
	tst.w	camera_x
	bgt.s	.to_the_right
	moveq	#-1,d1
.to_the_right:
	move.w	d1,split_side
	cmp.w	front_side,d1
	bne.s	.on_the_first
	bsr	swap_roads
.on_the_first:
	moveq	#0,d0
	tst.w	split_side
	bmi.s	.straight_on
	moveq	#1,d0
	bra.s	.straight_on
.branch:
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
	bne	.on
	tst.b	fork_passed
	bne	.done
	cmp.w	#FORKS,stage
	bge	.done
	cmp.l	#FORK_SEEN,d3
	bgt	.done
	cmp.l	#-FORK_GONE,d3
	ble	.done
	move.w	stage,d0
	add.w	d0,d0
	lea	fork_kinds(pc),a0
	move.w	(a0,d0.w),d0
	bne.s	.kind_known
	cmp.l	#SPLIT_SEEN,d3
	bgt	.done
	move.w	#1,split_shown
	bsr	split_colours
	moveq	#1,d0				; (the second road is the right one)
.kind_known:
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
	tst.w	split_shown
	beq.s	.is_it_gone
	cmp.l	#-SPLIT_GONE,d3
	bgt	.split_view
	bra.s	.gone
.is_it_gone:
	cmp.l	#-FORK_GONE,d3
	bgt.s	.view
.gone:
	bsr	lost_rivals
	move.w	fork_turned,-(sp)
	bsr	fork_reset
	move.w	(sp)+,d0
	add.w	d0,turned_before
	st	fork_passed
	bra	.done

.split_view:
	move.l	d3,d0				; the rows from there on, and to where there are lane lines again
	bsr	row_at
	move.w	d0,fork_row
	move.l	d3,d0
	add.l	#SPLIT_LANES,d0
	bsr	row_at
	move.w	d0,lanes_row
	bra	.turned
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
swap_roads:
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
	beq	.done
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
	tst.l	d0
	ble.s	.next
	tst.w	split_shown
	bne.s	.split
	tst.w	(a0)
	beq.s	.next
	muls	front_side,d0
	asr.l	#1,d0
	bra.s	.move
.split:
	mulu	d0,d0				; how far that road is from straight ahead
	lsr.l	#8,d0
	mulu	#SPLIT_BEND,d0
	swap	d0
	tst.w	front_side
	bpl.s	.second_is_right
	neg.w	d0
.second_is_right:
	tst.b	fork_passed
	bne.s	.from_ours
	tst.w	(a0)
	bne.s	.move
	neg.w	d0
	bra.s	.move
.from_ours:
	tst.w	(a0)
	beq.s	.next
	add.w	d0,d0				; or from the player's road
.move:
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
	beq	.done
	tst.w	split_shown
	bne	place_split_signs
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

; one for each way, side by side
place_split_signs:
	move.l	fork_z,d0
	add.l	#SPLIT_SIGN,d0
	cmp.l	#Z_GONE,d0
	blt.s	.none
	cmp.l	#Z_FAR,d0
	bge.s	.none
	add.w	d4,d0
	moveq	#0,d1				; d1 = the middle between the roads, from the road the player is on
	tst.b	fork_passed
	beq.s	.before
	move.w	#SPLIT_SIGN_X,d1
	muls	front_side,d1
.before:
	move.w	d0,ob_z(a0)
	move.w	d0,OBJECT+ob_z(a0)
	sub.w	#17,d1
	move.w	d1,ob_x(a0)
	add.w	#34,d1
	move.w	d1,OBJECT+ob_x(a0)
	move.l	#chevron_left_ladder,ob_ladder(a0)
	move.l	#chevron_right_ladder,OBJECT+ob_ladder(a0)
	move.w	#SIGN_HALF+2,(a1)+
	move.w	#SIGN_HALF+2,(a1)+
	lea	2*OBJECT(a0),a0
	subq.w	#2,d7
.none:
	rts

; --- a split: the bend, and the back playfield

; the bend of the road taken, on top of the track's. Called after fork_update. Changes d0-d2
split_update:
	clr.w	split_bend
	clr.w	split_turned
	move.w	split_side,d2
	beq.s	.done
	move.l	fork_z,d1
	neg.l	d1				; d1 = how far beyond the fork
	move.l	#SPLIT_BEND,d0
	cmp.l	#SPLIT_HOLD,d1
	ble.s	.hold
	sub.w	#SPLIT_HOLD,d1
	cmp.w	#SPLIT_EASE,d1
	blt.s	.easing
	move.w	#(SPLIT_BEND/64*(SPLIT_HOLD+SPLIT_EASE/2))/512,d0	; straight again. The view stays turned
	muls	d2,d0
	add.w	d0,turned_before
	clr.w	split_side
	rts
.easing:
	mulu	d1,d0
	divu	#SPLIT_EASE,d0
	neg.w	d0
	add.w	#SPLIT_BEND,d0			; d0 = bend. Its sum so far, as in track.s: what it was, and its mean from there
	move.w	d0,split_bend
	add.w	#SPLIT_BEND,d0
	lsr.w	#1,d0
	mulu	d1,d0
	add.l	#SPLIT_BEND*SPLIT_HOLD,d0
	bra.s	.sum
.hold:
	move.w	d0,split_bend
	mulu	d1,d0
.sum:
	add.l	d0,d0
	swap	d0
	muls	d2,d0
	move.w	d0,split_turned
	muls	split_bend,d2
	move.w	d2,split_bend
.done:
	rts

; the first row that is not beyond a distance. in: d0.l. out: d0.w, FIRST_ROW to ALL_ROWS. Changes d1
row_at:
	cmp.l	#ROAD_HEIGHT*256/ALL_ROWS+1,d0
	ble.s	.all
	move.l	d0,d1
	lsr.l	#1,d1
	add.l	#ROAD_HEIGHT*256,d1
	divu	d0,d1
	moveq	#FIRST_ROW,d0
	cmp.w	d0,d1
	ble.s	.done
	move.w	d1,d0
	rts
.all:
	move.w	#ALL_ROWS,d0
.done:
	rts

; the far rows' colours again, without lane lines. Changes d0-d1/a0-a1
split_colours:
	move.l	road_floor+fl_colours,a0
	lea	colours_no_lanes,a1
	moveq	#FAR_ROWS-1,d1
.row:
	move.l	(a0)+,(a1)+
	move.w	(a0)+,d0
	move.w	d0,(a1)+			; tarmac,
	move.w	d0,(a1)+			; and again in place of the line
	addq.l	#2,a0
	move.l	(a0)+,(a1)+
	move.l	(a0)+,(a1)+
	dbra	d1,.row
	rts

; what the two parts that change with the distance to the fork come to. out: d0.l = pixels, d1.l = pixels a row, both 16.16. Changes nothing else
split_place:
	move.l	fork_z,d0
	move.w	d0,d1
	muls	d1,d1
	lsr.l	#8,d1
	mulu	#SPLIT_BEND/ROAD_HEIGHT,d1
	muls	#-2*SPLIT_BEND,d0
	rts

; for floor_update: move the rows beyond the fork, and take their lane lines away. floor_seen is complete, for a straight road. Changes d0-d7/a0-a5
split_rows:
	tst.b	fork_passed
	bne	.colours			; then it is a bend like any other
	move.w	fork_row(pc),d7
	subq.w	#FIRST_ROW+1,d7
	bmi.s	.colours
	bsr	split_place
	tst.w	front_side
	bpl.s	.first_is_left
	neg.l	d0
	neg.l	d1
.first_is_left:
	move.w	camera_x,d5
	muls	#65536/ROAD_HEIGHT,d5
	add.l	d1,d5				; d5 = the bitmap column at the left moves by this much a row
	add.l	#ROAD_LEFT<<16,d0
	move.l	d5,d6
	asr.l	#1,d6
	add.l	d0,d6
	move.l	d5,d0
	asl.l	#2,d0
	add.l	d0,d6				; d6 = where it is in FIRST_ROW
	move.w	camera_z,d4
	lea	floor_seen+FIRST_ROW*8,a0
	lea	road_rows+FIRST_ROW*4,a1
	lea	split_widths+4(pc),a2
	lea	floor_columns-COLUMN_MIN*4,a3
.row:
	move.w	(a1)+,d1
	add.w	d4,d1
	move.w	(a1)+,d2
	tst.b	d1				; bit 7 is the band
	bpl.s	.even
	add.w	#FLOOR_ROW*2,d2
.even:
	move.l	(a2),d0
	addq.l	#8,a2
	tst.w	front_side
	bpl.s	.to_left
	neg.l	d0
.to_left:
	add.l	d6,d0
	add.l	d5,d6
	swap	d0
	add.w	d0,d0
	add.w	d0,d0
	move.l	(a3,d0.w),d0			; BPLCON1 : byte offset
	add.w	d2,d0
	move.l	d0,(a0)
	addq.l	#8,a0
	dbra	d7,.row
.colours:
	move.w	fork_row(pc),d7
	cmp.w	#FAR_ROWS,d7
	ble.s	.far
	moveq	#FAR_ROWS,d7
.far:
	move.w	lanes_row(pc),d0
	sub.w	d0,d7
	ble.s	.done
	lsl.w	#3,d0
	lea	floor_seen+4,a0
	add.w	d0,a0
	move.l	#colours_no_lanes,d1
	sub.l	road_floor+fl_colours,d1
	bra.s	.next
.pale:
	add.l	d1,(a0)
	addq.l	#8,a0
.next:
	dbra	d7,.pale
.done:
	rts

; for floor_update: the lines of near rows, with lane lines before the fork, then none, then lane lines again. in: a0, a1, a3, a5 and d3 as for LANE_LINE, d7.w = lines, a2 = near
; colours, d4.w and d5.w = colour 11 in the two bands. Changes d0-d7/a0-a1
split_lines:
	move.w	d7,-(sp)
	move.w	lanes_row(pc),d6
	sub.w	#FAR_ROWS,d6
	bpl.s	.some
	moveq	#0,d6
.some:
	move.w	d6,d7
	bsr.s	.lines				; far away
	move.w	fork_row(pc),d7
	sub.w	#FAR_ROWS,d7
	sub.w	d6,d7
	bpl.s	.some_2
	moveq	#0,d7
.some_2:
	add.w	d7,d6
	move.w	d4,-(sp)
	move.w	4(a2),d4			; tarmac
	bsr.s	.lines
	move.w	(sp)+,d4
	move.w	(sp)+,d7
	sub.w	d6,d7
.lines:
	subq.w	#1,d7
	bmi.s	.no_lines
.line:
	LANE_LINE	0
	lea	FLOOR_COPPER(a0),a0
	dbra	d7,.line
.no_lines:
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

; all the lines of the second road. \1 = 1: it is on the right of the first, -1: on the left. \2 = 1: of a split. In each, first what is in two planes, then the kerbs
; in: a1 = first line, a2 = road_widths or split_widths, a3 and a5 = steps, a4 = first_masks, d5 = row * 4, d6 and d7 = the middles. out: d5
ROAD_LINES	macro
.row\@:
	sf	row_used
	move.w	(a2)+,d2			; half the tarmac,
	move.w	(a2)+,d3			; and with the kerb
	move.l	d6,d4
	move.l	d7,d1
	ifne	\2
	move.l	(a2)+,d0			; they bend away from each other
	ifgt	\1
	add.l	d0,d4
	sub.l	d0,d1
	else
	sub.l	d0,d4
	add.l	d0,d1
	endc
	endc
	swap	d4				; d4 = middle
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
	ifne	\2
	bne.s	.go_on\@
	tst.w	most_word			; but a bend may only come onto it further down
	bpl	.finished
.go_on\@:
	else
	beq	.finished
	endc
	add.l	a5,d6
	add.l	a3,d7
	lea	SCREEN_ROW(a1),a1
	addq.w	#4,d5
	cmp.w	last_row(pc),d5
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
	beq	draw_tunnel			; (never both)
	movem.l	a1/a4/a6,-(sp)
	lea	first_masks(pc),a4
	move.w	#SCREEN_WORDS,least_word
	move.w	#-1,most_word
	tst.w	split_shown
	bne	.split
	move.w	#ALL_ROWS*4,last_row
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
	ROAD_LINES	1,0
.on_the_left:
	ROAD_LINES	-1,0

.split:
	move.w	fork_row(pc),d0			; (all rows once it is behind)
	cmp.w	#FIRST_ROW,d0
	ble	.nothing
	lsl.w	#2,d0
	move.w	d0,last_row
	move.w	camera_x,d7
	neg.w	d7
	muls	#65536/ROAD_HEIGHT,d7
	move.l	d7,a3
	move.l	d7,a5
	bsr	split_place
	tst.w	front_side
	bpl.s	.second_right
	neg.l	d0
	neg.l	d1
.second_right:
	move.l	#(SCREEN_W/2)<<16,d6
	move.l	d6,d7
	tst.b	fork_passed
	bne.s	.passed
	sub.l	d0,d7
	sub.l	d1,a3
	bra.s	.steps
.passed:
	add.l	d0,d0
	add.l	d1,d1
.steps:
	add.l	d0,d6
	add.l	d1,a5
	move.l	a5,d0				; to the middle of FIRST_ROW
	asr.l	#1,d0
	add.l	d0,d6
	move.l	a5,d0
	asl.l	#2,d0
	add.l	d0,d6
	move.l	a3,d0
	asr.l	#1,d0
	add.l	d0,d7
	move.l	a3,d0
	asl.l	#2,d0
	add.l	d0,d7
	add.l	#(HORIZON+FIRST_ROW)*SCREEN_ROW+GUARD_WORDS*2,a1
	lea	split_widths(pc),a2
	moveq	#FIRST_ROW*4,d5
	tst.w	front_side
	bmi	.split_left
	ROAD_LINES	1,1
.split_left:
	ROAD_LINES	-1,1
.nothing:
	moveq	#FIRST_ROW*4,d5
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
; the same for a split, and SPLIT_BEND * z, which is how far a road with that bend has turned aside, in pixels, 16.16
split_widths:
	rept	SCREEN_H-HORIZON-FIRST_ROW
	dc.w	(125*(2*(REPTN+FIRST_ROW)+1)+ROAD_HEIGHT)/(2*ROAD_HEIGHT),(ROAD_EDGE*(2*(REPTN+FIRST_ROW)+1)+ROAD_HEIGHT)/(2*ROAD_HEIGHT)
	ifgt	ROAD_HEIGHT*512/(2*(REPTN+FIRST_ROW)+1)-4096
	dc.l	SPLIT_BEND*4096
	else
	dc.l	SPLIT_BEND*ROAD_HEIGHT*512/(2*(REPTN+FIRST_ROW)+1)
	endc
	endr
least_word:	dc.w	0
last_row:	dc.w	0				; * 4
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
	beq	.off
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
	beq	bridge_water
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
	dc.b	'DESERT',0,0,'SNOW  ',0,0,'NIGHT ',0,0,'CITY  ',0,0,'BEACH ',0,0,'FINISH',0,0,'WALES ',0,0,'JAPAN ',0,0,'ALPS  ',0,0
names_right:
	dc.b	'DESERT',0,0,'  SNOW',0,0,' NIGHT',0,0,'  CITY',0,0,' BEACH',0,0,'FINISH',0,0,' WALES',0,0,' JAPAN',0,0,'  ALPS',0,0
	even
name_left:	dc.l	names_left
name_right:	dc.l	names_right

CHOICES		equ	3
place_order:						; for each fork: two places, and what there is instead if the race has been to one of them
	dc.w	8,7,1				; Japan or Wales
	dc.w	9,1,2				; the Alps or the desert
	dc.w	3,2,4				; twilight or snow
	dc.w	4,7,8				; the city, or the one that was not chosen at the first
fork_kinds:	dc.w	SPLIT,SPLIT,SPLIT,SPLIT		; in each stage: SPLIT, or 1 or -1 for a branch to the right or left
split_shown:	dc.w	0				; not 0: fork_on, and it is a split
split_side:	dc.w	0				; the half taken: 1 = right. 0 before that, and when its bend is over
split_bend:	dc.w	0				; to be added to the track's,
split_turned:	dc.w	0				; and to the way the view has turned
fork_row:	dc.w	0				; the first row nearer than the fork,
lanes_row:	dc.w	0				; and than where the lane lines begin again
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

	section	sets,bss
colours_no_lanes:	ds.b	FAR_ROWS*FAR_COLOURS
	section	program,code
