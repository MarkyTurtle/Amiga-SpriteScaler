; rivals.s - the other bikes
;
; Each keeps to a lane of its own, wandering a little, slows down for bends, and leans into them. One that is left far behind comes
; back as another one further ahead, so there is always someone to catch; and if the player is slow, one that is out of sight ahead
; comes back behind. One that is behind and faster comes past, and steers round the player to do so.
;
; Touching one: the bikes push each other apart and wobble. Running into the back of one much faster than it goes: a crash, as in crash.s.
;
; They are the last RIVALS of the objects. Their distances are kept here, as they can be behind the player, or too far ahead to see.
; test_rivals.py runs these routines on an emulated 68000.

LANE		equ	100				; from the middle of one lane to the next
WANDER		equ	24				; how far from it they go
RIVAL_EDGE	equ	160				; they stay on the road
RIVAL_SPEED	equ	21				; the slowest, on a straight. The fastest is almost 8 more
STAGE_GAIN	equ	128				; in 1/256
RIVAL_GAINS	equ	64				; how fast they speed up and slow down, in 1/256 per fiftieth
RIVAL_STEERS	equ	28				; sideways, in 1/16 per fiftieth
SEEN_FROM	equ	-900				; from this far behind they look out for the player,
CLEARANCE	equ	44				; and pass at this distance
LEFT_BEHIND	equ	-1200
FAR_AHEAD	equ	3400				; they do not get further ahead than this
SLOW_PLAYER	equ	18
BIKE_LENGTH	equ	60
BIKE_WIDTH	equ	18
HARD_HIT	equ	7				; from this difference in speed on, it is a crash
BUMP_TIME	equ	16

	rsreset
rv_z		rs.l	1	; distance ahead, in 1/256. Must be first
rv_x		rs.w	1	; in 1/16
rv_lane		rs.w	1	; where it is steering to, in 1/16
rv_home		rs.w	1	; the middle of its lane, in 1/16
rv_speed	rs.w	1	; in 1/256
rv_base		rs.w	1	; its speed on a straight, in 1/256
rv_timer	rs.w	1	; until it picks another place in its lane
rv_push		rs.w	1	; after a touch: sideways, in 1/16 per fiftieth,
rv_bumped	rs.w	1	; for so long
rv_ahead	rs.w	1	; not 0 if it was in front of the player last time
RIVAL		rs.b	0

; to the start. Changes d0-d1/a0-a1
rivals_reset:
	move.w	#1985,seed
	lea	rivals(pc),a0
	lea	rivals_start(pc),a1
	moveq	#RIVALS*RIVAL/2-1,d0
.copy:
	move.w	(a1)+,(a0)+
	dbra	d0,.copy
	clr.w	bump_time
	rts

; d0.w = a random number. Changes nothing else
random:
	move.w	seed(pc),d0
	mulu	#25173,d0
	add.w	#13849,d0
	move.w	d0,seed
	lsr.w	#3,d0				; the lowest bits are the least random
	rts

; in: d4.w = distance the player has gone this time, d5.w = in how many fiftieths. Changes d0-d3/d6-d7/a0-a3
rivals_update:
	lea	rivals(pc),a2
	lea	objects+OBJECT*(SCENERY+FLAGS),a3
	moveq	#RIVALS-1,d7
.rival:
	moveq	#0,d0
	move.w	d4,d0
	lsl.l	#8,d0
	sub.l	d0,(a2)
	move.w	d5,d6
	bra	.ticked
.tick:
	moveq	#0,d0
	move.w	rv_speed(a2),d0
	add.l	d0,(a2)

	move.w	bend,d0				; slower in bends: by almost 5 in the sharpest
	bpl.s	.to_the_right
	neg.w	d0
.to_the_right:
	lsr.w	#2,d0
	move.w	rv_base(a2),d1
	sub.w	d0,d1
	move.w	rv_speed(a2),d0
	cmp.w	d1,d0
	beq.s	.speed_done
	bgt.s	.slower
	add.w	#RIVAL_GAINS,d0
	cmp.w	d1,d0
	ble.s	.set_speed
	move.w	d1,d0
	bra.s	.set_speed
.slower:
	sub.w	#RIVAL_GAINS,d0
	cmp.w	d1,d0
	bge.s	.set_speed
	move.w	d1,d0
.set_speed:
	move.w	d0,rv_speed(a2)
.speed_done:

	tst.w	rv_bumped(a2)
	beq.s	.steady
	subq.w	#1,rv_bumped(a2)
	move.w	rv_push(a2),d0
	add.w	rv_x(a2),d0
	move.w	d0,rv_lane(a2)
	bra	.place

; coming up behind the player? Then make for a clear way past
.steady:
	move.l	(a2),d0
	asr.l	#8,d0
	cmp.w	#HIT_Z-BIKE_LENGTH,d0
	bge.s	.no_player
	cmp.w	#SEEN_FROM,d0
	ble.s	.no_player
	move.w	camera_x,d1
	asl.w	#4,d1
	move.w	rv_x(a2),d0
	sub.w	d1,d0
	bmi.s	.on_his_left
	cmp.w	#CLEARANCE*16,d0
	bge.s	.no_player
	add.w	#CLEARANCE*16,d1
	cmp.w	#RIVAL_EDGE*16,d1
	ble.s	.pass
	sub.w	#CLEARANCE*32,d1
	bra.s	.pass
.on_his_left:
	cmp.w	#-CLEARANCE*16,d0
	ble.s	.no_player
	sub.w	#CLEARANCE*16,d1
	cmp.w	#-RIVAL_EDGE*16,d1
	bge.s	.pass
	add.w	#CLEARANCE*32,d1
.pass:
	move.w	d1,rv_lane(a2)
	move.w	#60,rv_timer(a2)
	bra.s	.steer
.no_player:
	subq.w	#1,rv_timer(a2)
	bgt.s	.steer
	bsr	random
	and.w	#127,d0
	add.w	#60,d0
	move.w	d0,rv_timer(a2)
	bsr	random
	and.l	#$ffff,d0
	divu	#WANDER*32+1,d0
	swap	d0
	sub.w	#WANDER*16,d0
	add.w	rv_home(a2),d0
	move.w	d0,rv_lane(a2)
.steer:
	move.w	rv_lane(a2),d1
	move.w	rv_x(a2),d0
	sub.w	d0,d1
	cmp.w	#RIVAL_STEERS,d1
	ble.s	.not_far_right
	moveq	#RIVAL_STEERS,d1
.not_far_right:
	cmp.w	#-RIVAL_STEERS,d1
	bge.s	.not_far_left
	moveq	#-RIVAL_STEERS,d1
.not_far_left:
	add.w	d1,d0
.place:
	cmp.w	#RIVAL_EDGE*16,d0
	ble.s	.not_right
	move.w	#RIVAL_EDGE*16,d0
.not_right:
	cmp.w	#-RIVAL_EDGE*16,d0
	bge.s	.not_left
	move.w	#-RIVAL_EDGE*16,d0
.not_left:
	move.w	d0,rv_x(a2)
.ticked:
	dbra	d6,.tick

	move.l	(a2),d3
	asr.l	#8,d3				; d3 = distance
	cmp.w	#LEFT_BEHIND,d3
	bgt.s	.not_lost
	bsr	random				; the next one
	and.w	#1023,d0
	add.w	#2300,d0
	move.w	d0,d3
	bsr	random
	and.w	#$7ff,d0
	add.w	#RIVAL_SPEED*256,d0
	move.w	stage,d1			; a little faster in each stage
	mulu	#STAGE_GAIN,d1
	add.w	d1,d0
	move.w	d0,rv_base(a2)
	move.w	d0,rv_speed(a2)
	move.w	rv_home(a2),rv_x(a2)
	move.w	rv_home(a2),rv_lane(a2)
	clr.w	rv_bumped(a2)
	bra.s	.set_distance
.not_lost:
	cmp.w	#FAR_AHEAD,d3
	ble.s	.distance_done
	move.w	#FAR_AHEAD,d3
	cmp.w	#SLOW_PLAYER,speed		; if the player is slow, others come past from behind
	bgt.s	.set_distance
	bsr	random
	and.w	#511,d0
	move.w	#LEFT_BEHIND+100,d3
	add.w	d0,d3
.set_distance:
	ext.l	d3
	move.l	d3,d0
	lsl.l	#8,d0
	move.l	d0,(a2)
.distance_done:

; the object. move_objects has still to take off the player's distance
	move.w	rv_x(a2),d0
	asr.w	#4,d0
	move.w	d0,ob_x(a3)
	cmp.w	#Z_GONE,d3
	blt.s	.not_seen
	cmp.w	#Z_FAR,d3
	bge.s	.not_seen
	move.l	#rival_ladder+RIVAL_FRAME,d1	; upright
	move.w	rv_lane(a2),d0			; or leaning to where it is going,
	sub.w	rv_x(a2),d0
	cmp.w	#6*16,d0
	bgt.s	.lean_right
	cmp.w	#-6*16,d0
	blt.s	.lean_left
	cmp.w	#1200,bend			; or into a bend
	bgt.s	.lean_right
	cmp.w	#-1200,bend
	bge.s	.image
.lean_left:
	sub.l	#RIVAL_FRAME,d1
	bra.s	.image
.lean_right:
	add.l	#RIVAL_FRAME,d1
.image:
	move.l	d1,ob_ladder(a3)
	bra.s	.set_object
.not_seen:
	clr.l	ob_ladder(a3)
	move.w	#Z_FAR-1,d3
.set_object:
	add.w	d4,d3
	move.w	d3,ob_z(a3)
	lea	RIVAL(a2),a2
	lea	OBJECT(a3),a3
	dbra	d7,.rival
	rts

; has the player touched one? Changes d0-d3/d7/a0/a2
rivals_touch:
	lea	rivals(pc),a2
	moveq	#RIVALS-1,d7
.rival:
	move.l	(a2),d3
	asr.l	#8,d3				; d3 = distance
	move.w	rv_ahead(a2),d2			; d2 = was it in front?
	moveq	#0,d0
	cmp.w	#HIT_Z,d3
	ble.s	.level
	moveq	#1,d0
.level:
	move.w	d0,rv_ahead(a2)
	bne	.next
	cmp.w	#HIT_Z-BIKE_LENGTH,d3
	bge.s	.beside
	tst.w	d2				; right past it in one step?
	beq	.next
.beside:
	tst.w	crash
	bne	.next
	tst.w	bump_time
	bne	.next
	move.w	rv_x(a2),d1
	asr.w	#4,d1
	sub.w	camera_x,d1			; d1 = how far to the right it is
	move.w	d1,d0
	bpl.s	.right
	neg.w	d0
.right:
	cmp.w	#BIKE_WIDTH,d0
	bge	.next

	move.w	#48,rv_push(a2)			; it goes one way, and the player the other
	move.w	#-3*256,bump_push
	tst.w	d1
	bpl.s	.pushed
	neg.w	rv_push(a2)
	neg.w	bump_push
.pushed:
	move.w	#BUMP_TIME,rv_bumped(a2)
	move.w	speed,d0
	move.w	rv_speed(a2),d1
	lsr.w	#8,d1
	tst.w	d2
	beq.s	.wobble
	sub.w	d1,d0				; from behind: how hard?
	cmp.w	#HARD_HIT,d0
	blt.s	.nudge
	bsr	crash_start
	bra.s	.next
.nudge:
	add.w	#2*256,rv_speed(a2)
	subq.w	#2,d1
	bpl.s	.set_speed
	moveq	#0,d1
.set_speed:
	cmp.w	speed,d1
	bge.s	.wobble
	move.w	d1,speed
.wobble:
	move.w	#BUMP_TIME,bump_time
.next:
	lea	RIVAL(a2),a2
	dbra	d7,.rival
	rts

; distance, lane, speed at the start, speed later
RIVAL_AT	macro
	dc.l	(\1)*256
	dc.w	(\2)*LANE*16,(\2)*LANE*16,(\2)*LANE*16,(\3)*256,(\4)*256,60,0,0,1
	endm
rivals_start:
	RIVAL_AT	420,1,16,23
	RIVAL_AT	700,-1,16,25
	RIVAL_AT	1000,0,16,27
rivals:
	RIVAL_AT	420,1,16,23
	RIVAL_AT	700,-1,16,25
	RIVAL_AT	1000,0,16,27
seed:		dc.w	1985
bump_time:	dc.w	0				; the player's wobble after a touch: how much longer,
bump_push:	dc.w	0				; and sideways, in 1/256 per fiftieth
