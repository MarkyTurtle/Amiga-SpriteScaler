; fog.s - the hidden stage in the night: a fog bank between the tombs, and later a thunderstorm around the haunted houses
;
; Fog is the set's other colours, and nothing drawn beyond a certain distance. It comes and goes as the sandstorm does (weather_part in storm.s).
;
; When lightning strikes, the sky, the ground and the road become pale for a moment, twice, while what stands there keeps its colours: so it is dark against the light. Those colours are
; worked out a little before they are needed. The bolt is made of rectangles on the front playfield, as a tunnel is. The thunder comes later.
; No more than two flashes in a second, and seconds between strikes: more of them can harm people who are sensitive to it.
;
; Where all this happens depends on the distance alone.

FOG_PLACE	equ	HIDDEN_PLACE
FOG_SEES	equ	900				; how far, where it is thickest
FOG_GROWS	equ	3000
FLASH		equ	5				; fiftieths of light,
FLASH_AGAIN	equ	25				; the second one, and its end
FLASH_END	equ	30
THUNDER		equ	45				; and when it can be heard
FLASH_READY	equ	900				; the colours are made ready so long before
BOLT_TOP	equ	0
BOLT_STEP	equ	4				; lines of each part of the bolt
BOLT_WIDE	equ	2
BOLT_SIDE	equ	9				; the part that the side branch begins at
BOLT_REACH	equ	56				; it stays within so many pixels of where it starts

; called when travelled is up to date. in: d4.w = distance this time. Changes d0-d3/a0-a2
fog_update:
	sf	rain_on
	bsr	flash_update
	cmp.w	#FOG_PLACE,place
	bne	.none
	tst.w	phase
	beq	.none
	move.l	#STAGE_17-FOG_AT,d1
	move.l	#FOG_LENGTH,d2
	move.w	#FOG_GROWS,d3
	move.w	#FOG_SEES,d0
	bsr	weather_part

	move.l	travelled,d1
	add.l	#STAGE_17-RAIN_AT,d1
	sub.l	checkpoint,d1			; d1 = how far into the thunderstorm
	bmi	.none
	cmp.l	#RAIN_LENGTH,d1
	bge	.none
	st	rain_on
	tst.w	fade_step
	bne	.none
	tst.w	look_shown
	bne	.none
	cmp.w	#FOG_PLACE,colours_shown
	bne	.none
	lea	strikes(pc),a0
	moveq	#0,d3
	move.w	d4,d3
.strike:
	moveq	#0,d0
	move.w	(a0)+,d0
	beq	.none
	move.w	(a0)+,d2			; its place on the screen
	sub.l	d1,d0				; d0 = how far to it
	bgt	.ahead
	add.l	d3,d0
	ble	.strike				; over
	tst.b	flash_ready			; now
	beq	.none
	sf	flash_ready
	move.w	d2,bolt_x
	clr.w	flash_time
	bra	.none
.ahead:
	cmp.l	#FLASH_READY,d0
	bgt	.none
	tst.b	flash_ready
	beq	make_flash
.none:
	rts

; the light, and the thunder after it. Changes d0-d1/a0-a2
flash_update:
	move.w	flash_time(pc),d0
	bmi	.done
	move.w	d0,d1
	add.w	ticks,d0
	move.w	d0,flash_time
	tst.w	d1				; (the first is seen however slow the machine is)
	beq	.on
	cmp.w	#FLASH,d0
	blt	.on
	cmp.w	#FLASH_AGAIN,d0
	blt	.off
	cmp.w	#FLASH_END,d0
	blt	.on
	cmp.w	#THUNDER,d0
	blt	.off
	move.w	#-1,flash_time
	lea	fx_thunder,a0
	bsr	fx_play
.off:
	tst.b	flash_on
	beq	.done
	sf	flash_on
	lea	colours_new,a0
	bra	use_colours
.on:
	tst.b	no_flashes			; one of the options: only the thunder
	bne	.off
	tst.b	flash_on
	bne	.done
	st	flash_on
	lea	colours_mixed,a0
	bra	use_colours
.done:
	rts

; the colours for it: halfway to a pale blue, but not those of the front playfield. Changes d0-d2/d7/a0-a1
make_flash:
	st	flash_ready
	lea	colours_new,a0
	lea	colours_mixed,a1
	move.l	#$0eee0eee,d7
	move.w	#SCREEN_COLOURS/4-1,d0
.pair:
	move.l	#$0bbe0bbe,d1
	MIDDLE_OF	(a0),d1
	addq.l	#4,a0
	move.l	d1,(a1)+
	dbra	d0,.pair
	lea	colours_new,a0
	lea	colours_mixed,a1
	moveq	#7-1,d0
.front:
	move.w	(a0)+,(a1)+
	dbra	d0,.front
	move.w	#$fff,colours_mixed+(4-1)*2	; the bolt
	rts

; before the objects. in: a1 = screen buffer, a4 = its clear list. The blitter must have finished. out: a4 moved on. Changes d0-d7/a0/a2-a3
draw_bolt:
	tst.b	flash_on
	beq	.none
	bsr	fill_ready
	move.w	bolt_x(pc),d7
	move.w	d7,d0
	sub.w	#BOLT_REACH,d0
	move.w	d7,d1
	add.w	#BOLT_REACH+BOLT_WIDE,d1
	moveq	#BOLT_TOP,d2
	move.w	#BOLT_TOP+32*BOLT_STEP,d3
	bsr	clear_box
	lea	bolt(pc),a3
	moveq	#%100,d4
	move.w	#BOLT_TOP,-(sp)
.part:
	move.b	(a3)+,d0			; from one column to the next
	move.b	(a3)+,d1
	ext.w	d0
	ext.w	d1
	cmp.w	d0,d1
	beq	.end
	add.w	d7,d0
	add.w	d7,d1
	addq.w	#BOLT_WIDE,d1
	move.w	(sp),d2
	add.w	#BOLT_STEP,(sp)
	move.w	(sp),d3
	bsr	fill_box
	bra	.part
.end:
	tst.w	(a3)				; the side branch starts again further up
	beq	.over
	move.w	#BOLT_TOP+BOLT_SIDE*BOLT_STEP,(sp)
	bra	.part
.over:
	addq.l	#2,sp
.none:
	rts
; for each part its left and right end, from bolt_x; the end is where they are the same
bolt:
	dc.b	-2,1, 1,4, 4,7, 7,10, 4,10, -2,4, -2,2, 2,6, 6,10, 9,10, 8,9, 8,13
	dc.b	13,18, 18,23, 16,23, 9,16, 2,9, 2,4, 4,6, 6,8, 8,14, 14,20, 17,20, 14,17
	dc.b	11,14, 11,14, 14,17, 17,20, 20,23, 18,23, 18,20
	dc.b	0,0
	dc.b	3,8, -2,3, -7,-2, -8,-7, -9,-8, -15,-9, -21,-15, -27,-21, -27,-25, -25,-23, -27,-23, -31,-27
	dc.b	-35,-31, -36,-35
	dc.b	0,0
	dc.b	0,0
	even
; how far into the thunderstorm, and which column of the screen
strikes:	dc.w	1700,90, 8800,236, 13400,130, 18600,70, 24600,210, 0
flash_time:	dc.w	-1				; since it struck
bolt_x:		dc.w	0
flash_on:	dc.b	0
flash_ready:	dc.b	0
rain_on:	dc.b	0
	even
