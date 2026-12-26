; input.s - the joystick in port 2

; in: a6 = CUSTOM. out: d0.w = -1 left, 1 right; d1.w = -1 up, 1 down; d2.b = not 0 if fire is pressed. Changes d3
read_joystick:
	move.w	JOY1DAT(a6),d2
	move.w	d2,d3				; up and down are the difference of two bits
	lsr.w	#1,d3
	eor.w	d2,d3
	moveq	#0,d0
	btst	#1,d2
	beq.s	.not_right
	moveq	#1,d0
.not_right:
	btst	#9,d2
	beq.s	.not_left
	moveq	#-1,d0
.not_left:
	moveq	#0,d1
	btst	#0,d3
	beq.s	.not_down
	moveq	#1,d1
.not_down:
	btst	#8,d3
	beq.s	.not_up
	moveq	#-1,d1
.not_up:
	btst	#7,$bfe001
	seq	d2
	rts
