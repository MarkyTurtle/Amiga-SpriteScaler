; input.s - the joystick in port 2, and the mouse in port 1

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

; the joystick's second button. A joystick with one button never seems to have it pressed. out: d3.b = not 0 if it is
read_button_2:
	move.w	#$ff00,POTGO(a6)		; (both ports' lines are held high: a button pulls its own down)
	btst	#14-8,POTINP(a6)
	seq	d3
	rts

; how far the mouse has moved since the last time. out: d0.w = to the right, d1.w = down, d2.b, d3.b = not 0 if the left or the right button is pressed
read_mouse:
	move.w	#$ff00,POTGO(a6)
	move.w	JOY0DAT(a6),d1
	move.w	mouse_before(pc),d2
	move.w	d1,mouse_before
	move.b	d1,d0
	sub.b	d2,d0				; they count from 0 to 255 and on from 0
	ext.w	d0
	lsr.w	#8,d1
	lsr.w	#8,d2
	sub.b	d2,d1
	ext.w	d1
	btst	#6,$bfe001
	seq	d2
	btst	#10-8,POTINP(a6)
	seq	d3
	rts
mouse_before:	dc.w	0
