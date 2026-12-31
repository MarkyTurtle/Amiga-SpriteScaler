; controls.s - the joystick or the mouse, and the options on the title
;
;		steer		throttle		brake
; joystick	left, right	fire, or up		the second button, or down
;   FIRE BRAKE			the second button, or up	fire, or down
;   AUTO GAS			always			fire, the second button, or down: for a joystick with one button
; mouse		sideways	left button		right button
;
; The mouse holds a position, not a direction: as far as it has been moved from the middle, so far the rider leans, and there are three speeds for it. On the title both work, whichever is chosen: a push of the mouse is as good as one of the
; joystick. The bike is ridden with the joystick unless the options say otherwise.

MOUSE_PUSH	equ	40				; steps that are one push of the joystick, on the title
MENU_ROWS	equ	7				; as many as the table has: TABLE_ROWS
MENU_TIME	equ	20*50				; how long the options stay if nothing happens
ROW_BUTTONS	equ	1				; the rows are in the order of the options in scores.s, but this one is MOUSE_ROW instead for who rides with the mouse
ROW_BACK	equ	6
MOUSE_ROW	equ	6				; (in the tables below)

; in: a6 = CUSTOM. out: as read_joystick: d0.w = -1 left, 1 right; d1.w = -1 up or throttle, 1 down or brake; d2.b = not 0 if fire is pressed. Changes d3
read_controls:
	bsr	read_mouse
	move.b	d2,mouse_fire
	move.b	d3,mouse_brake
	tst.b	playing
	beq.s	.title
	tst.b	use_mouse
	beq.s	.joystick
	moveq	#0,d1
	move.b	mouse_speed,d1
	add.w	d1,d1
	muls	.speeds(pc,d1.w),d0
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
	cmp.b	#1,buttons
	bcs.s	.buttons
	bhi.s	.automatic
	tst.b	d3				; the other way round. (d2 stays what it is: fire)
	beq.s	.no_second
	moveq	#-1,d1
.no_second:
	tst.b	d2
	bra.s	.brake
.automatic:
	moveq	#-1,d1
	or.b	d2,d3
	bra.s	.brake
.buttons:					; d2 = throttle, d3 = brake, which counts more
	tst.b	d2
	beq.s	.no_throttle
	moveq	#-1,d1
.no_throttle:
	tst.b	d3
.brake:
	beq.s	.done
	moveq	#1,d1
.done:
	rts
.speeds:	dc.w	10,16,26			; what a step of the mouse does for the lean, in 1/256: with 16 of them, 64 steps are all of it
.title:
	movem.w	d0-d1,-(sp)
	bsr	read_joystick
	or.b	mouse_fire(pc),d2
	move.w	d0,d3
	or.w	d1,d3
	movem.w	(sp)+,d3/a0
	bne.s	.done				; the joystick is being held (movem leaves the flags alone)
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

; the title: up or down go from START GAME to OPTIONS and back, fire takes the one that is chosen. The options are in the table's place, and the last of them leads back. in: d0-d2 as from
; read_controls, but d2.b only if fire has just been pressed. out: d2.b = not 0: start a race. Changes d1/d3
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
	bpl.s	.options
	tst.w	d1
	beq.s	.held
	clr.w	title_time			; it stays a while
	tst.b	title_page
	bne.s	.to_title			; (from the table a push only brings it)
	eor.w	#1,main_row
	bra.s	.held
.to_title:
	st	title_wanted
	bra.s	.held
.options:
	tst.w	d1
	beq.s	.change				; left or right
	add.w	menu_row(pc),d1
	bpl.s	.not_first
	moveq	#MENU_ROWS-1,d1
.not_first:
	cmp.w	#MENU_ROWS,d1
	blt.s	.known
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
	bmi.s	.main
	moveq	#0,d2
	cmp.w	#ROW_BACK,menu_row
	beq.s	menu_close
.change:						; to the next, or with left to the one before
	move.b	d3,menu_ready
	move.w	menu_row(pc),d1
	cmp.w	#ROW_BACK,d1
	beq.s	.done
	st	options_touched
	bsr	option_row
	lea	options,a0
	add.w	d1,a0
	move.b	option_values(pc,d1.w),d2
	move.b	(a0),d3
	tst.w	d0
	bmi.s	.before
	addq.b	#1,d3
	cmp.b	d2,d3
	bcs.s	.chosen
	moveq	#0,d3
	bra.s	.chosen
.before:
	subq.b	#1,d3
	bpl.s	.chosen
	move.b	d2,d3
	subq.b	#1,d3
.chosen:
	move.b	d3,(a0)
	moveq	#0,d2
.done:
	rts
.main:
	tst.b	title_page			; with the table it says PRESS FIRE
	bne.s	.done
	tst.w	main_row
	beq.s	.done
	moveq	#0,d2
	clr.w	menu_row
	rts
option_values:	dc.b	2,3,2,4,2,2,3			; how many of each there are
	even

; back from the options, which go to the disk if they are not what is there. Changes d1/a0
menu_close:
	move.w	#-1,menu_row
	clr.w	main_row
	st	title_wanted
	bra	options_keep

; the row of the buttons is for the mouse's speed if that is what the bike is ridden with. in: d1.w = row. out: d1.w = place in options, option_values and menu_first
option_row:
	cmp.w	#ROW_BUTTONS,d1
	bne.s	.same
	tst.b	use_mouse
	beq.s	.same
	moveq	#MOUSE_ROW,d1
.same:
	rts

; what this machine is. Three rows: processor and chips, chip memory, and the other kinds of memory by turns. Changes d0-d5/a0-a3
show_machine:
	lea	text_machine,a0			; (map.s: from there the processor)
	lea	text_cpu(pc),a1
	move.l	(a0),(a1)
	move.b	4(a0),4(a1)
	move.l	#'AGA ',d0
	tst.b	aga
	bne.s	.chips
	move.l	#'ECS ',d0
	btst	#5,VPOSR(a6)			; which Agnus?
	bne.s	.chips
	move.l	#'OCS ',d0
.chips:
	lsr.l	#8,d0
	move.b	d0,11(a1)
	lsr.w	#8,d0
	move.b	d0,10(a1)
	swap	d0
	move.b	d0,9(a1)
	move.l	a1,a0
	moveq	#TABLE_ROWS,d0
	bsr	title_print
	lea	text_chip(pc),a0
	move.l	chip_memory,d2
	moveq	#TABLE_ROWS+1,d0
	bsr.s	.memory
	movem.l	other_sizes,d2-d3
	lea	text_slow(pc),a0
	tst.l	d2
	beq.s	.fast
	tst.l	d3
	beq.s	.the_other
	btst	#6,vblank_count+1
	beq.s	.the_other
.fast:
	lea	text_fast(pc),a0
	move.l	d3,d2
.the_other:
	moveq	#TABLE_ROWS+2,d0
.memory:						; a0 = text, d2.l = bytes, d0.w = row
	add.l	#$ffff,d2			; (Kickstart keeps a little of it for itself)
	clr.w	d2
	moveq	#10,d3
	lsr.l	d3,d2				; in K
	lea	11(a0),a1
	moveq	#6-1,d3
.digit:
	divu	#10,d2				; (up to 640M)
	swap	d2
	add.b	#'0',d2
	move.b	d2,-(a1)
	clr.w	d2
	swap	d2
	bne.s	.next
	subq.w	#1,d3				; no zeros in front
	bmi.s	.written
.blank:
	move.b	#' ',-(a1)
	dbra	d3,.blank
	bra.s	.written
.next:
	dbra	d3,.digit
.written:
	bra	title_print

; what the options say, in all of the table's rows. Changes d0-d5/a0-a3
show_menu:
	moveq	#MENU_ROWS-1,d0
.option:
	move.w	d0,-(sp)
	moveq	#0,d2				; (BACK)
	move.w	d0,d1
	cmp.w	#ROW_BACK,d0
	beq.s	.known
	bsr	option_row
	lea	options,a0
	move.b	(a0,d1.w),d2
	add.b	menu_first(pc,d1.w),d2
.known:
	mulu	#12,d2
	lea	menu_text(pc),a0
	add.w	d2,a0
	moveq	#' ',d1				; the one that is chosen has a dash at each side
	cmp.w	menu_row(pc),d0
	bne.s	.other
	moveq	#'-',d1
.other:
	move.b	d1,(a0)
	move.b	d1,11(a0)
	bsr	title_print
	move.w	(sp)+,d0
	dbra	d0,.option
	bra	show_machine
menu_first:	dc.b	1,3,6,8,12,14,16		; the first of its texts
	even
menu_text:
	dc.b	'    BACK    '			; (the first and last are spaces: see above)
	dc.b	'  JOYSTICK  '
	dc.b	'   MOUSE    '
	dc.b	'  FIRE GAS  '
	dc.b	' FIRE BRAKE '
	dc.b	'  AUTO GAS  '
	dc.b	' TIME LIMIT '
	dc.b	'  NO LIMIT  '
	dc.b	' ALL SOUND  '
	dc.b	'  NO MUSIC  '
	dc.b	' MUSIC ONLY '
	dc.b	'  NO SOUND  '
	dc.b	' 50HZ FAST  '
	dc.b	' 25HZ RICH  '
	dc.b	' FLASHES ON '
	dc.b	' NO FLASHES '
	dc.b	' MOUSE SLOW '
	dc.b	' MOUSE MID  '
	dc.b	' MOUSE FAST '
text_cpu:	dc.b	'68000    OCS'
text_chip:	dc.b	'CHIP       K'
text_slow:	dc.b	'SLOW       K'
text_fast:	dc.b	'FAST       K'

steer_to:	dc.w	0				; the lean that the mouse asks for
push_x:		dc.w	0				; how far the mouse has gone since the last push
push_y:		dc.w	0
menu_row:	dc.w	-1				; the option that is lit, or -1: they are not there
menu_time:	dc.w	0				; since something was done with them
main_row:	dc.w	0				; on the title: 0 = START GAME, 1 = OPTIONS
title_wanted:	dc.b	0				; not 0: the logo's page has to come back now
menu_ready:	dc.b	0				; has the joystick been let go?
mouse_fire:	dc.b	0
mouse_brake:	dc.b	0
options_touched:	dc.b	0				; has any been changed since the machine was turned on?
	even
	even
