; controls.s - the joystick or the mouse, and the options on the title
;
;		steer		throttle		brake
; joystick	left, right	fire, or up		the second button, or down
; mouse		sideways	left button		right button
;
; The mouse holds a position, not a direction: as far as it has been moved from the middle, so far the rider leans. On the title both work, whichever is chosen: the mouse's right button brings the options,
; and in them, or for a name, a push of the mouse is as good as one of the joystick. A race that is started with the mouse's button is ridden with the mouse.

MOUSE_SHIFT	equ	4				; what the mouse does for the lean: 64 of its steps are all of it
MOUSE_PUSH	equ	40				; steps that are one push of the joystick, on the title
MENU_ROWS	equ	3
MENU_TIME	equ	20*50				; how long the options stay if nothing happens
ROW_CONTROL	equ	0
ROW_TIME	equ	1
ROW_START	equ	2

; in: a6 = CUSTOM. out: as read_joystick: d0.w = -1 left, 1 right; d1.w = -1 up or throttle, 1 down or brake; d2.b = not 0 if fire is pressed. Changes d3
read_controls:
	bsr	read_mouse
	move.b	d2,mouse_fire
	move.b	d3,mouse_brake
	tst.b	playing
	beq.s	.title
	tst.b	use_mouse
	beq.s	.joystick
	asl.w	#MOUSE_SHIFT,d0
	add.w	steer_to(pc),d0
	cmp.w	#LEANS*256,d0
	ble.s	.not_too_right
	move.w	#LEANS*256,d0
.not_too_right:
	cmp.w	#-LEANS*256,d0
	bge.s	.not_too_left
	move.w	#-LEANS*256,d0
.not_too_left:
	move.w	d0,steer_to
	moveq	#0,d0
	moveq	#0,d1
	bra.s	.buttons
.joystick:
	bsr	read_joystick
	bsr	read_button_2
	tst.w	d1
	bgt.s	.done
.buttons:					; d2 = throttle, d3 = brake, which counts more
	tst.b	d2
	beq.s	.no_throttle
	moveq	#-1,d1
.no_throttle:
	tst.b	d3
	beq.s	.done
	moveq	#1,d1
.done:
	rts
.title:
	movem.w	d0-d1,-(sp)
	bsr	read_joystick
	or.b	mouse_fire(pc),d2
	move.w	d0,d3
	or.w	d1,d3
	movem.w	(sp)+,d3/a0
	bne.s	.done				; the joystick is being held (movem leaves the flags alone)
	tst.w	entry_row
	bpl.s	.listen
	tst.w	menu_row
	bpl.s	.listen
	clr.l	push_x				; (and push_y) nothing to choose: somebody may just have touched it
	tst.b	mouse_brake
	beq.s	.done
	moveq	#-1,d1				; but its right button brings the options
	rts
.listen:
	add.w	push_x(pc),d3
	move.w	d3,push_x
	bsr.s	.push
	beq.s	.no_x
	move.w	d3,d0
	clr.w	push_x
.no_x:
	move.w	a0,d3
	add.w	push_y(pc),d3
	move.w	d3,push_y
	bsr.s	.push
	beq.s	.done
	move.w	d3,d1
	clr.w	push_y
	rts
.push:						; d3 = -1, 0 or 1
	cmp.w	#MOUSE_PUSH,d3
	bge.s	.more
	cmp.w	#-MOUSE_PUSH,d3
	ble.s	.less
	moveq	#0,d3
	rts
.more:
	moveq	#1,d3
	rts
.less:
	moveq	#-1,d3
	rts

; the options: up or down on the title brings them. in: d0-d2 as from read_controls, but d2.b only if fire has just been pressed. out: d2.b = not 0: start a race. Changes d1/d3
menu_update:
	move.w	d0,d3
	or.w	d1,d3
	seq	d3
	tst.b	menu_ready
	beq.s	.held				; each push counts once
	tst.b	d3
	bne.s	.no_push
	clr.w	menu_time
	tst.w	menu_row
	bmi.s	.open
	tst.w	d1
	beq.s	.change				; left or right
	add.w	menu_row(pc),d1
	bpl.s	.not_first
	moveq	#MENU_ROWS-1,d1
.not_first:
	cmp.w	#MENU_ROWS,d1
	blt.s	.known
.open:
	moveq	#0,d1
.known:
	move.w	d1,menu_row
.held:
	move.b	d3,menu_ready
.no_push:
	tst.b	d2
	beq.s	.done
	clr.w	menu_time
	tst.w	menu_row
	bmi.s	.at_once
	cmp.w	#ROW_START,menu_row
	beq.s	.start
	moveq	#0,d2
.change:
	move.b	d3,menu_ready
	cmp.w	#ROW_TIME,menu_row
	bgt.s	.done
	beq.s	.time
	not.b	use_mouse
	rts
.time:
	not.b	cheat
.done:
	rts
.at_once:					; fire, without looking at the options
	tst.b	mouse_fire
	beq.s	.start
	st	use_mouse
.start:
	move.w	#-1,menu_row
	rts

; what the options say, in the table's rows: all of them, and one of the other rows each time. Changes d0-d5/a0-a3
show_menu:
	moveq	#MENU_ROWS,d0
.option:
	move.w	d0,-(sp)
	bsr.s	.row
	move.w	(sp)+,d0
	subq.w	#1,d0
	bne.s	.option
	move.w	table_turn(pc),d0
	addq.w	#1,d0
	cmp.w	#TITLE_ROWS-1,d0
	blt.s	.turn
	moveq	#-1,d0
.turn:
	move.w	d0,table_turn
	addq.w	#1,d0
.row:
	lea	text_press(pc),a0
	cmp.w	#TITLE_ROWS-1,d0
	beq.s	.print
	lea	text_none(pc),a0
	cmp.w	#1+MENU_ROWS,d0
	bge.s	.print
	move.w	d0,d1
	cmp.w	#1+ROW_CONTROL,d0
	bne.s	.not_control
	tst.b	use_mouse
	bra.s	.which
.not_control:
	cmp.w	#1+ROW_TIME,d0
	bne.s	.only_one
	tst.b	cheat
.which:
	beq.s	.only_one
	addq.w	#3,d1				; the other thing it can say
.only_one:
	mulu	#12,d1
	lea	menu_text(pc),a0
	add.w	d1,a0
	moveq	#' ',d1				; the one that is chosen has a dash at each side
	move.w	menu_row(pc),d2
	addq.w	#1,d2
	cmp.w	d0,d2
	bne.s	.other
	moveq	#'-',d1
.other:
	move.b	d1,(a0)
	move.b	d1,11(a0)
.print:
	bra	title_print
menu_text:
	dc.b	'  OPTIONS   '			; (the first and last are spaces: see above)
	dc.b	'  JOYSTICK  '
	dc.b	' TIME LIMIT '
	dc.b	' START RACE '
	dc.b	'   MOUSE    '
	dc.b	'  NO LIMIT  '

steer_to:	dc.w	0				; the lean that the mouse asks for
push_x:		dc.w	0				; how far the mouse has gone since the last push
push_y:		dc.w	0
menu_row:	dc.w	-1				; the option that is lit, or -1: they are not there
menu_time:	dc.w	0				; since something was done with them
menu_ready:	dc.b	0				; has the joystick been let go?
mouse_fire:	dc.b	0
mouse_brake:	dc.b	0
use_mouse:	dc.b	0
	even
