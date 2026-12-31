; rivals.s - the other bikes
;
; There are more of them in each stage: rival_numbers. Each has a pace of its own, from one that is soon caught to one that is almost as fast as
; the player, and most of those that join later are fast.
;
; Each keeps to a lane of its own on a straight, wandering a little. In a bend they slow down, make for the inside, one behind another, and lean over. They
; keep out of each other's way: the one behind gives way. One that is left behind comes
; back as another one further ahead, so there is always someone to catch; and if the player is slow, one that is out of sight ahead
; comes back behind. One that is behind and faster comes past, and steers round the player to do so.
;
; Touching one: the bikes push each other apart and wobble. Running into the back of one much faster than it goes: a crash, as in crash.s.
;
; They are the last RIVALS of the objects. Their distances are kept here, as they can be behind the player, or too far ahead to see.
; test_rivals.py runs these routines on an emulated 68000.

LANE		equ	66				; from the middle of one lane to the next
WANDER		equ	14				; how far from it they go
RIVAL_EDGE	equ	113				; they stay on the road
INSIDE		equ	74				; from the middle of the road to the line they take in a bend,
BEND_LINE	equ	900				; from this sharp on,
SHARP		equ	4800
SHARP_SPEED	equ	27
BEND_DEEP	equ	2400				; and right over from this
STAGE_GAIN	equ	200				; how much faster they are in each stage, in 1/256,
TOP_RIVAL	equ	42				; but no faster than this. The player's MAX_SPEED is 44
RIVAL_GAINS	equ	64				; how fast they speed up and slow down, in 1/256 per fiftieth
LAUNCH_GAINS	equ	112				; but off the start line, up to LAUNCHED,
LAUNCHED	equ	24				; a little faster than the player can
RIVAL_STEERS	equ	28				; sideways, in 1/16 per fiftieth
SEEN_FROM	equ	-900				; from this far behind they look out for the player,
CLEARANCE	equ	44				; and pass at this distance,
SQUEEZE		equ	24				; or this if there is no more room
LEFT_BEHIND	equ	-1200				; for a slow player, who may be passed again,
LEFT_FAST	equ	-400				; and for a fast one
FAR_AHEAD	equ	3400				; they do not get further ahead than this
SLOW_PLAYER	equ	24
BIKE_LENGTH	equ	60
BIKE_WIDTH	equ	18
HARD_HIT	equ	9				; from this difference in speed on, it is a crash
BUMP_TIME	equ	16
TOO_CLOSE	equ	80				; to each other: along the road,
TOO_NEAR	equ	24				; and across it
GIVE_WAY	equ	20				; sideways, in 1/16 per fiftieth
TURNED_FAR	equ	512				; up to this distance a rival is seen from the side,
TURNED_FROM	equ	5				; if it is a fifth of that or more to the left or right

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
rv_pace		rs.w	1	; how good a rider: speed on a straight in the first stage, in 1/256
RIVAL		rs.b	0

turned_rivals:	dc.l	0				; the LADDER_ENTRYs of those seen from the right, then of those from the left. 0: not on this machine, or not yet (stages.s)
turned_now:	dcb.b	RIVALS,0
	even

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
	clr.w	give_way_to
	clr.w	passed
	rts

; d0.w = a random number. Changes nothing else
random:
	move.w	seed(pc),d0
	mulu	#25173,d0
	add.w	#13849,d0
	move.w	d0,seed
	lsr.w	#3,d0				; the lowest bits are the least random
	rts

; in: d4.w = distance the player has gone this time, d5.w = in how many fiftieths. Changes d0-d3/d5-d7/a0-a3
rivals_update:
	move.w	stage,d0
	add.w	d0,d0
	lea	rival_numbers(pc),a0
	move.w	(a0,d0.w),rivals_now
	cmp.w	#PHASE_FINISHED,phase		; after the race they go on, and do not come back
	blt	.racing_still
	clr.w	rivals_now
.racing_still:
	move.w	bend,d0				; slower in bends: by almost 6 in one that the player can only just take at full speed,
	bpl.s	.to_the_right
	neg.w	d0
.to_the_right:
	move.w	#$7fff,d2
	cmp.w	#SHARP,d0			; and in those that nobody can, at most this
	ble.s	.not_so_sharp
	move.w	#SHARP_SPEED*256,d2
.not_so_sharp:
	move.w	d2,bend_most
	lsr.w	#2,d0
	move.w	d0,d1
	lsr.w	#2,d1
	add.w	d1,d0
	move.w	d0,bend_slows
	moveq	#2,d1				; which of five leans in this bend: upright, or over to one side, once or twice
	move.w	bend,d0
	cmp.w	#BEND_LINE,d0
	ble	.not_right_bend
	addq.w	#1,d1
	cmp.w	#BEND_DEEP,d0
	ble	.bend_done
	addq.w	#1,d1
	bra	.bend_done
.not_right_bend:
	cmp.w	#-BEND_LINE,d0
	bge	.bend_done
	subq.w	#1,d1
	cmp.w	#-BEND_DEEP,d0
	bge	.bend_done
	subq.w	#1,d1
.bend_done:
	move.w	d1,bend_lean
	lea	rivals(pc),a2
	lea	objects+OBJECT*(SCENERY+FLAGS),a3
	moveq	#RIVALS-1,d7
.rival:
	cmp.w	rivals_now(pc),d7		; not in the race yet, or no longer, and out of sight?
	blt	.racing
	cmp.l	#FAR_AHEAD*256,(a2)
	blt	.racing
	move.l	#FAR_AHEAD*256,(a2)
	move.w	#1,rv_ahead(a2)
	move.w	#FAR_AHEAD,d3
	bra	.not_seen
.racing:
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

	move.w	rv_base(a2),d1
	sub.w	bend_slows(pc),d1
	cmp.w	bend_most(pc),d1
	ble.s	.not_sharp
	move.w	bend_most(pc),d1
.not_sharp:
	move.w	rv_speed(a2),d0
	cmp.w	d1,d0
	beq	.speed_done
	bgt	.slower
	add.w	#RIVAL_GAINS,d0
	cmp.w	#LAUNCHED*256,d0
	bge	.launched
	add.w	#LAUNCH_GAINS-RIVAL_GAINS,d0
.launched:
	cmp.w	d1,d0
	ble	.set_speed
	move.w	d1,d0
	bra	.set_speed
.slower:
	sub.w	#RIVAL_GAINS,d0
	cmp.w	d1,d0
	bge	.set_speed
	move.w	d1,d0
.set_speed:
	move.w	d0,rv_speed(a2)
.speed_done:

	cmp.l	#(Z_FAR+200)*256,(a2)		; nobody sees where it is on the road, so it stays there
	ble.s	.near_enough
	tst.b	works_on
	beq	.ticked
.near_enough:
	tst.w	rv_bumped(a2)
	beq	.steady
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
	bge	.no_player
	cmp.w	#SEEN_FROM,d0
	ble	.no_player
	move.w	camera_x,d1
	asl.w	#4,d1
	move.w	rv_x(a2),d0
	sub.w	d1,d0
	bmi	.on_his_left
	cmp.w	#CLEARANCE*16,d0
	bge	.no_player
	add.w	#CLEARANCE*16,d1
	cmp.w	#RIVAL_EDGE*16,d1
	ble	.pass
	sub.w	#CLEARANCE*32,d1		; no room there: the other side,
	cmp.w	#SQUEEZE*16,d0
	blt	.pass
	move.w	#RIVAL_EDGE*16,d1		; unless it will just do
	bra	.pass
.on_his_left:
	cmp.w	#-CLEARANCE*16,d0
	ble	.no_player
	sub.w	#CLEARANCE*16,d1
	cmp.w	#-RIVAL_EDGE*16,d1
	bge	.pass
	add.w	#CLEARANCE*32,d1
	cmp.w	#-SQUEEZE*16,d0
	bgt	.pass
	move.w	#-RIVAL_EDGE*16,d1
.pass:
	move.w	d1,rv_lane(a2)
	move.w	#60,rv_timer(a2)
	bra	.steer
.no_player:
	move.w	bend,d1				; in a bend: to the inside
	move.w	#INSIDE*16,d0
	cmp.w	#BEND_LINE,d1
	bgt	.inside
	neg.w	d0
	cmp.w	#-BEND_LINE,d1
	bge	.straight
.inside:
	move.w	rv_home(a2),d1			; not all on quite the same line
	asr.w	#2,d1
	add.w	d1,d0
	move.w	d0,rv_lane(a2)
	move.w	#1,rv_timer(a2)			; and out again after it
	bra	.steer
.straight:
	subq.w	#1,rv_timer(a2)
	bgt	.steer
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
	tst.b	works_on			; a lane closed ahead?
	beq	.all_open
	cmp.w	#WORKS_OPEN*16,d1
	ble	.all_open
	move.l	(a2),d0
	asr.l	#8,d0
	sub.l	works_z,d0
	cmp.l	#-WORKS_WARNING,d0
	blt	.all_open
	cmp.l	#WORKS_LENGTH,d0
	bgt	.all_open
	move.w	#WORKS_OPEN*16,d1
.all_open:
	tst.b	rocks_on			; rocks on the road ahead?
	beq	.no_rocks
	move.l	(a2),d0
	asr.l	#8,d0
	sub.w	rock_z,d0
	cmp.w	#-ROCK_WARNING,d0
	blt	.no_rocks
	cmp.w	#60,d0
	bgt	.no_rocks
	tst.w	rock_x
	bmi	.at_the_left
	cmp.w	#ROCK_OPEN*16,d1
	ble	.no_rocks
	move.w	#ROCK_OPEN*16,d1
	bra	.no_rocks
.at_the_left:
	cmp.w	#-ROCK_OPEN*16,d1
	bge	.no_rocks
	move.w	#-ROCK_OPEN*16,d1
.no_rocks:
	move.w	rv_x(a2),d0
	sub.w	d0,d1
	cmp.w	#RIVAL_STEERS,d1
	ble	.not_far_right
	moveq	#RIVAL_STEERS,d1
.not_far_right:
	cmp.w	#-RIVAL_STEERS,d1
	bge	.not_far_left
	moveq	#-RIVAL_STEERS,d1
.not_far_left:
	add.w	d1,d0
.place:
	cmp.w	#RIVAL_EDGE*16,d0
	ble	.not_right
	move.w	#RIVAL_EDGE*16,d0
.not_right:
	cmp.w	#-RIVAL_EDGE*16,d0
	bge	.not_left
	move.w	#-RIVAL_EDGE*16,d0
.not_left:
	move.w	d0,rv_x(a2)
.ticked:
	dbra	d6,.tick

	move.l	(a2),d3
	asr.l	#8,d3				; d3 = distance
	move.w	#LEFT_BEHIND,d0
	cmp.w	#SLOW_PLAYER,speed
	ble	.behind
	move.w	#LEFT_FAST,d0
.behind:
	cmp.w	d0,d3
	bgt	.not_lost
	move.w	#FAR_AHEAD,d3
	cmp.w	rivals_now(pc),d7
	bge	.set_distance
	bsr	random				; the next one
	and.w	#1023,d0
	add.w	#2300,d0
	move.w	d0,d3
	bsr	random
	and.w	#$1ff,d0			; not always quite as fast
	sub.w	#$100,d0
	add.w	rv_pace(a2),d0
	move.w	stage,d1			; a little faster in each stage
	mulu	#STAGE_GAIN,d1
	add.w	d1,d0
	cmp.w	#TOP_RIVAL*256,d0
	ble	.fast_enough
	move.w	#TOP_RIVAL*256,d0
.fast_enough:
	move.w	d0,rv_base(a2)
	move.w	d0,rv_speed(a2)
	move.w	rv_home(a2),rv_x(a2)
	move.w	rv_home(a2),rv_lane(a2)
	clr.w	rv_bumped(a2)
	bra	.set_distance
.not_lost:
	cmp.w	#FAR_AHEAD,d3
	ble	.distance_done
	move.w	#FAR_AHEAD,d3
	cmp.w	#SLOW_PLAYER,speed		; if the player is slow, others come past from behind
	bgt	.set_distance
	cmp.w	rivals_now(pc),d7
	bge	.set_distance
	bsr	random
	and.w	#511,d0
	move.w	#LEFT_BEHIND+100,d3
	add.w	d0,d3
.set_distance:					; (that is not passing the player)
	moveq	#0,d0
	cmp.w	#HIT_Z,d3
	ble	.now_behind
	moveq	#1,d0
.now_behind:
	move.w	d0,rv_ahead(a2)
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
	blt	.not_seen
	cmp.w	#Z_FAR,d3
	bge	.not_seen
	move.w	bend_lean(pc),d1		; d1 = which of five leans: for the bend,
	move.w	rv_lane(a2),d0			; and to where it is going
	sub.w	rv_x(a2),d0
	cmp.w	#6*16,d0
	ble	.not_going_right
	addq.w	#1,d1
.not_going_right:
	cmp.w	#-6*16,d0
	bge	.not_going_left
	subq.w	#1,d1
.not_going_left:
	tst.w	d1
	bpl	.not_least
	moveq	#0,d1
.not_least:
	cmp.w	#4,d1
	ble	.not_most
	moveq	#4,d1
.not_most:
	cmp.w	#2,d1				; upright, near, and to one side of the player: then it is seen from there
	bne	.from_behind
	move.l	turned_rivals(pc),d1
	beq	.no_others
	lea	turned_now(pc),a0
	add.w	d7,a0
	cmp.w	#TURNED_FAR,d3
	bge	.not_turned
	move.w	ob_x(a3),d0
	sub.w	camera_x,d0
	bmi	.on_the_left
	add.l	#RIVAL_FRAME,d1
	neg.w	d0
.on_the_left:
	muls	#-TURNED_FROM,d0
	tst.b	(a0)				; (once it is, it stays so for a little longer)
	beq	.not_yet
	move.w	d0,-(sp)
	asr.w	#2,d0
	add.w	(sp)+,d0
.not_yet:
	cmp.w	d3,d0
	blt	.not_turned
	st	(a0)
	bra	.has_ladder
.not_turned:
	sf	(a0)
.no_others:
	moveq	#2,d1
.from_behind:
	cmp.w	#MISTY_FROM,d3			; far away in the mist it is paler: the stage's set has pictures for that
	blt	.clear
	tst.w	tunnel_on
	bne	.clear
	move.w	place,d0
	cmp.w	set_loaded,d0
	bne	.clear
	add.w	d0,d0
	add.w	d0,d0
	lea	misty_rivals(pc),a0
	move.l	(a0,d0.w),d0
	beq	.clear
	move.b	.leans(pc,d1.w),d1
	mulu	#(STEPS-MISTY_STEP)*LADDER_ENTRY,d1
	add.l	d0,d1
	add.l	set_area+set_ladders,d1
	add.l	#set_area-MISTY_STEP*LADDER_ENTRY,d1
	bra	.has_ladder
.leans:	dc.b	0,0,1,2,2			; there are only three
	even
.clear:
	mulu	#RIVAL_FRAME,d1
	add.l	#rival_ladder,d1
.has_ladder:
	move.l	d1,ob_ladder(a3)
	bra	.set_object
.not_seen:
	clr.l	ob_ladder(a3)
	move.w	#Z_FAR-1,d3
.set_object:
	add.w	d4,d3
	move.w	d3,ob_z(a3)
	lea	RIVAL(a2),a2
	lea	OBJECT(a3),a3
	dbra	d7,.rival

; do any get in each other's way? Each is compared with one other each time, and with all of them in turn
	move.w	give_way_to,d6
	addq.w	#1,d6
	cmp.w	#RIVALS,d6
	blt	.in_turn
	moveq	#1,d6
.in_turn:
	move.w	d6,give_way_to
	lea	rivals(pc),a0
	move.w	d6,d0
	mulu	#RIVAL,d0
	lea	(a0,d0.w),a1			; a1 = the other
	moveq	#RIVALS-1,d5
	moveq	#RIVALS-1,d2
	sub.w	d6,d2				; d2 = how many there are after that
.pair:
	move.l	(a0),d0
	sub.l	(a1),d0
	bpl.s	.next_pair			; it is the one behind that gives way. The other way round comes up too
	cmp.l	#-TOO_CLOSE*256,d0
	ble	.next_pair
	tst.w	rv_bumped(a0)
	bne	.next_pair
	move.l	(a0),d0				; going round the player comes first
	cmp.l	#HIT_Z*256,d0
	bge	.not_passing
	cmp.l	#SEEN_FROM*256,d0
	bgt	.next_pair
.not_passing:
	move.w	rv_x(a0),d0
	sub.w	rv_x(a1),d0
	moveq	#GIVE_WAY,d1
	tst.w	d0
	bpl	.to_right
	neg.w	d0
	neg.w	d1
.to_right:
	cmp.w	#TOO_NEAR*16,d0
	bge	.next_pair
	move.w	d1,rv_push(a0)
	move.w	#RIVALS-1,rv_bumped(a0)
	move.w	rv_speed(a1),d0
	sub.w	#128,d0
	cmp.w	rv_speed(a0),d0
	bge	.next_pair
	move.w	d0,rv_speed(a0)
.next_pair:
	lea	RIVAL(a0),a0
	lea	RIVAL(a1),a1
	dbra	d2,.other
	lea	rivals(pc),a1			; and then from the first
	moveq	#RIVALS,d2
.other:
	dbra	d5,.pair
	rts
give_way_to:	dc.w	0
MISTY_FROM	equ	704				; the distance from which on depth_table says MISTY_STEP or more
misty_rivals:						; for each place, from its set's first LADDER_ENTRY
	dc.l	0,0,MIST_RIVALS_2,0,0,0,0,0,0,0,0,0,0,MIST_RIVALS_13,MIST_RIVALS_14,0,0,0,0,0,0,0,MIST_RIVALS_22,MIST_RIVALS_23,0
passed:		dc.w	0				; how many the player has passed, less those that have passed him, but not less than 0

; has the player touched one? Changes d0-d3/d7/a0/a2
rivals_touch:
	lea	rivals(pc),a2
	moveq	#RIVALS-1,d7
.rival:
	move.w	d7,d0				; not on the same road: see fork.s
	add.w	d0,d0
	lea	rival_other(pc),a0
	tst.w	(a0,d0.w)
	bne	.next
	move.l	(a2),d3
	asr.l	#8,d3				; d3 = distance
	move.w	rv_ahead(a2),d2			; d2 = was it in front?
	moveq	#0,d0
	cmp.w	#HIT_Z,d3
	ble	.level
	moveq	#1,d0
.level:
	move.w	d0,rv_ahead(a2)
	add.w	d2,passed			; one more if it was in front and is not now, one less if the other way round
	sub.w	d0,passed
	bpl	.none_lost
	clr.w	passed				; (it was never in front of him)
.none_lost:
	tst.w	d0
	bne	.next
	cmp.w	#HIT_Z-BIKE_LENGTH,d3
	bge	.beside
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
	bpl	.right
	neg.w	d0
.right:
	cmp.w	#BIKE_WIDTH,d0
	bge	.next

	move.w	#48,rv_push(a2)			; it goes one way, and the player the other
	move.w	#-3*256,bump_push
	tst.w	d1
	bpl	.pushed
	neg.w	rv_push(a2)
	neg.w	bump_push
.pushed:
	move.w	#BUMP_TIME,rv_bumped(a2)
	move.w	speed,d0
	move.w	rv_speed(a2),d1
	lsr.w	#8,d1
	tst.w	d2
	beq	.wobble
	sub.w	d1,d0				; from behind: how hard?
	cmp.w	#HARD_HIT,d0
	blt	.nudge
	bsr	crash_start
	bra	.next
.nudge:
	add.w	#2*256,rv_speed(a2)
	subq.w	#2,d1
	bpl	.set_speed
	moveq	#0,d1
.set_speed:
	cmp.w	speed,d1
	bge	.wobble
	move.w	d1,speed
.wobble:
	move.w	#BUMP_TIME,bump_time
.next:
	lea	RIVAL(a2),a2
	dbra	d7,.rival
	rts

; distance, lane, pace, where it stands on the grid, and how long until it goes to its lane
RIVAL_AT	macro
	dc.l	(\1)*256
	dc.w	(\4)*16,(\4)*16,(\2)*LANE*16,0,(\3)*256,\5,0,0,1,(\3)*256
	endm
GRID	macro
	RIVAL_AT	FAR_AHEAD,-1,41,-LANE,20	; these join in later stages, the last first
	RIVAL_AT	FAR_AHEAD,1,32,LANE,20
	RIVAL_AT	FAR_AHEAD,0,40,0,20
	RIVAL_AT	FAR_AHEAD,-1,35,-LANE,20
	RIVAL_AT	306,1,38,36,20			; the first row
	RIVAL_AT	290,0,34,-36,250
	RIVAL_AT	228,-1,30,-78,20			; and the second, with the player in the middle of it
	RIVAL_AT	212,1,27,78,20
	endm
rivals_start:
	GRID
rivals:
	GRID
rival_numbers:	dc.w	4,5,6,7,8,8,4,5			; how many in each stage
bend_lean:	dc.w	0
bend_slows:	dc.w	0				; what the bend here takes off their speed,
bend_most:	dc.w	0				; and the most that it allows
rivals_now:	dc.w	0
seed:		dc.w	1985
bump_time:	dc.w	0				; the player's wobble after a touch: how much longer,
bump_push:	dc.w	0				; and sideways, in 1/256 per fiftieth
