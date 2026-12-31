; hidden.s - how the race ends in the three places that only a side road leads to
;
; There is no podium there and nobody with a cup. ceremony.s sees to the bike, the banner and the fire in the sky, and comes here when the rider stands beside his bike.
; In the night four ghosts come from between the trees and carry him off. Between the volcanoes a dragon lands, and he rides away on it. On the moon it is a
; saucer that comes for him, in the same way.
;
; Everything is worked out from the time. x and y of what is NEAR are pixels: from the middle of the screen, and from the line NEAR_LINE up.

NEAR_LINE	equ	HORIZON+ROAD_HEIGHT
LIFT_TOP	equ	PLAYER_TOP+PLAYER_LINES+2	; as high as the rider can be
GHOSTS		equ	4
GHOSTS_THERE	equ	180				; when what happens, in fiftieths after the bike has stopped
GHOSTS_LIFT	equ	195
GHOSTS_GO	equ	300
DRAGON_THERE	equ	170
DRAGON_JUMP	equ	185				; he jumps up,
DRAGON_ON	equ	215				; is on its back,
DRAGON_UP	equ	235				; it takes off
DRAGON_GOES	equ	320				; and flies away
DRAGON_X	equ	-44
DRAGON_BACK	equ	44				; how high its back is
SAUCER_BACK	equ	23				; and the saucer
JUMP_UP		equ	30
AWAY		equ	SCREEN_W+32			; player_x when he is gone: beyond the right edge. Not -1 as his image, as that brings up the title

; in: a0 = OBJECT, d4.w as in place_line, d7.w = ceremony_time, from JUMPS on. Changes d0-d7/a0-a1
hidden_ending:
	cmp.w	#HIDDEN_PLACE,place
	bne	dragon_ending

	move.w	#STAND,player_image		; --- the ghosts
	move.w	#SCREEN_W/2+BESIDE_BIKE,d2	; d2, d3 = where he is
	move.w	#RIDER_LINE,d3
	moveq	#0,d5				; d5.b = has he gone?
	move.w	d7,d0
	sub.w	#GHOSTS_LIFT,d0
	ble	.standing
	move.w	d7,d1				; kicking
	lsr.w	#3,d1
	and.w	#1,d1
	add.w	#STAND,d1
	move.w	d1,player_image
	cmp.w	#GHOSTS_GO-GHOSTS_LIFT,d0
	ble	.lifted
	move.w	#GHOSTS_GO-GHOSTS_LIFT,d0
	st	d5				; and gone
.lifted:
	move.w	d0,d1
	muls	#LIFT_TOP-RIDER_LINE,d1
	divs	#GHOSTS_GO-GHOSTS_LIFT,d1
	add.w	d1,d3
	muls	#-BESIDE_BIKE,d0
	divs	#GHOSTS_GO-GHOSTS_LIFT,d0
	add.w	d0,d2
.standing:
	move.w	d2,player_x
	tst.b	d5
	beq	.there
	move.w	#AWAY,player_x
.there:
	move.w	d3,player_y
	sub.w	#SCREEN_W/2,d2			; from here on as for objects
	neg.w	d3
	add.w	#NEAR_LINE+24,d3
	bpl	.above_ground
	moveq	#0,d3
.above_ground:
	move.w	#GHOSTS_THERE,d5		; d5 = how far they still have to come
	sub.w	d7,d5
	bpl	.coming
	moveq	#0,d5
.coming:
	mulu	#3,d5
	move.w	#NEAR+2,d6			; d6 = distance: in the end they fly away
	move.w	d7,d0
	sub.w	#GHOSTS_GO,d0
	ble	.not_yet
	lsl.w	#3,d0
	add.w	d0,d6
	cmp.w	#Z_FAR-64,d6
	bge	.done
.not_yet:
	add.w	d4,d6
	lea	ghost_x(pc),a1
	moveq	#GHOSTS-1,d4
.ghost:
	move.w	(a1)+,d0
	bmi	.from_left
	add.w	d5,d0
	bra	.from_right
.from_left:
	sub.w	d5,d0
.from_right:
	add.w	d2,d0
	move.w	d0,ob_x(a0)
	move.w	d7,d1				; up and down, each at its own time
	add.w	(a1)+,d1
	and.w	#63,d1
	cmp.w	#32,d1
	blt	.up
	neg.w	d1
	add.w	#64,d1
.up:
	lsr.w	#1,d1
	add.w	d3,d1
	move.w	d1,ob_y(a0)
	move.w	d6,ob_z(a0)
	move.l	#set_area+GHOST_22,d0
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)
	addq.w	#1,d6				; (never two at the same distance)
	lea	OBJECT(a0),a0
	dbra	d4,.ghost
.done:
	rts
ghost_x:	dc.w	-30,0,30,21,-62,40,62,11	; from him, and its time

back:		dc.w	DRAGON_BACK			; of what it is this time

; it comes from far away and high up. The same registers
dragon_ending:
	moveq	#0,d3				; d3 = how high, d6 = how far, d2 = x
	move.w	#NEAR+2,d6
	move.w	#DRAGON_X,d2
	move.w	#DRAGON_THERE,d0
	sub.w	d7,d0				; d0 = until it lands: 90 to 0
	ble	.landed
	move.w	d0,d1
	mulu	#16,d1
	add.w	d1,d6
	move.w	d0,d1
	mulu	#3,d1
	add.w	d1,d3
	add.w	d0,d0
	add.w	d0,d2
	bra	.dragon
.landed:
	move.w	d7,d0
	sub.w	#DRAGON_UP,d0
	ble	.dragon
	cmp.w	#DRAGON_GOES-DRAGON_UP,d0
	ble	.rises
	move.w	d0,d1
	sub.w	#DRAGON_GOES-DRAGON_UP,d1
	lsl.w	#3,d1
	add.w	d1,d6
	cmp.w	#Z_FAR-64,d6
	bge	.gone
	lsr.w	#2,d1
	add.w	d1,d2
	move.w	#DRAGON_GOES-DRAGON_UP,d0
.rises:
	muls	#NEAR_LINE-DRAGON_BACK-LIFT_TOP,d0
	divs	#DRAGON_GOES-DRAGON_UP,d0
	add.w	d0,d3
.dragon:
	move.w	d2,ob_x(a0)
	move.w	d3,ob_y(a0)
	add.w	d4,d6
	move.w	d6,ob_z(a0)
	move.l	#set_area+DRAGON_23,d0
	move.w	#DRAGON_BACK,back
	cmp.w	#HIDDEN_PLACE+1,place
	beq	.which
	move.l	#set_area+SAUCER_24,d0
	move.w	#SAUCER_BACK,back
.which:
	add.l	set_area+set_ladders,d0
	move.l	d0,ob_ladder(a0)

	move.w	#STAND,player_image		; and he
	cmp.w	#DRAGON_JUMP,d7
	bge	.jumps
	move.w	#SCREEN_W/2+BESIDE_BIKE,player_x
	move.w	#RIDER_LINE,player_y
	rts
.jumps:
	cmp.w	#DRAGON_ON,d7
	bge	.on_it
	move.w	d7,d0
	sub.w	#DRAGON_JUMP,d0			; d0 = how far through the jump
	move.w	d0,d1
	muls	#DRAGON_X-BESIDE_BIKE,d1
	divs	#DRAGON_ON-DRAGON_JUMP,d1
	add.w	#SCREEN_W/2+BESIDE_BIKE,d1
	move.w	d1,player_x
	move.w	d0,d1
	move.w	#NEAR_LINE-RIDER_LINE,d2
	sub.w	back(pc),d2
	muls	d2,d1
	divs	#DRAGON_ON-DRAGON_JUMP,d1
	add.w	#RIDER_LINE,d1
	moveq	#DRAGON_ON-DRAGON_JUMP,d2
	sub.w	d0,d2
	mulu	d0,d2
	mulu	#JUMP_UP*4,d2
	divu	#(DRAGON_ON-DRAGON_JUMP)*(DRAGON_ON-DRAGON_JUMP),d2
	sub.w	d2,d1
	move.w	d1,player_y
	mulu	#8,d0
	divu	#DRAGON_ON-DRAGON_JUMP,d0
	and.w	#7,d0
	add.w	#TUMBLE,d0
	move.w	d0,player_image
	rts
.on_it:
	add.w	#SCREEN_W/2,d2
	move.w	d2,player_x
	move.w	#NEAR_LINE,d0
	sub.w	back(pc),d0
	sub.w	d3,d0
	move.w	d0,player_y
	cmp.w	#DRAGON_GOES,d7
	blt	.seen
.gone:
	move.w	#STAND,player_image
	move.w	#LIFT_TOP,player_y
	move.w	#AWAY,player_x
.seen:
	rts
