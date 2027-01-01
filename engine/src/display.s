; display.s - the copper list, the screen buffers and the vertical blank interrupt
;
; There are three buffers, each with its copper list: one on the screen, one being drawn, and one that is ready and waits for its
; turn. So a frame that takes a little too long does not matter if those before it were quick. They are used in turn. Each is shown
; for one fiftieth of a second, or longer if the next is not ready: vblanks_late counts those.

SWITCH_LINE	equ	$1c

; in: a6 = CUSTOM
display_on:
	ifd	WIDE_FETCH
	bsr	fetch_setup
	endc
	movem.l	buffer_a,d0-d5			; the first is shown, the second will be drawn first
	move.l	d2,front_copper
	movem.l	d3-d5,back_buffer
	move.l	#screen_a,d2
	lea	copper_a,a1
	bsr	build_copper
	move.l	#screen_b,d2
	lea	copper_b,a1
	bsr	build_copper
	move.l	#screen_c,d2
	lea	copper_c,a1
	bsr	build_copper
	bsr	update_floor			; the lists need a floor before they are shown
	move.l	front_copper,a1
	bsr	update_floor_list
	bsr	update_player
	move.l	front_copper,a1
	bsr	update_player_list

	lea	palette+2,a0			; colour 0 belongs to the copper
	lea	COLOR00+2(a6),a1
	moveq	#7-1,d0
.colour:
	move.w	(a0)+,(a1)+
	dbra	d0,.colour
	lea	hud_colours(pc),a0
	lea	COLOR00+32(a6),a1
	moveq	#16-1,d0
.sprite_colour:
	move.w	(a0)+,(a1)+
	dbra	d0,.sprite_colour

	move.w	#$0020,BEAMCON0(a6)		; PAL, on ECS and AGA. Nothing on OCS, nor are the next three
	move.w	#0,FMODE(a6)
	move.w	#$0c20,BPLCON3(a6)
	move.w	#$0011,BPLCON4(a6)
	move.w	#0,BPLCON1(a6)
	ifd	WIDE_SPRITES
	bsr	wide_colours
	endc
	move.w	#$0024,BPLCON2(a6)		; sprites, then the front playfield, then the floor
	move.l	#$2c812cc1,DIWSTRT(a6)
	ifd	WIDE_FETCH
	move.l	fetch_from(pc),DDFSTRT(a6)
	move.w	screen_mod(pc),BPL1MOD(a6)
	else
	move.l	#$003000d0,DDFSTRT(a6)
	move.w	#SCREEN_MOD,BPL1MOD(a6)
	endc

	move.l	#vblank_irq,$6c.w
	bsr	build_first_copper
	move.l	front_copper,COP2LCH(a6)
	move.l	#copper_first,COP1LCH(a6)
	move.w	d0,COPJMP1(a6)
	move.w	#$7fff,DMACON(a6)
	move.w	#$87e0,DMACON(a6)		; bitplanes, sprites, copper, blitter; the blitter goes before the CPU
	move.w	#$c020,INTENA(a6)
	rts

; set up the back buffer's floor. Changes d0-d7/a0-a5
update_floor:
	move.l	back_copper,a1
; the same for the list in a1
update_floor_list:
	move.l	a1,-(sp)
	lea	copper_head_end-copper_head(a1),a0
	move.l	game_floor,a1
	move.l	floor_view,a2
	bsr	floor_update
	move.l	(sp)+,a1
	ifd	WIDE_FETCH
	bsr	fetch_list
	endc
	bra	set_floor_pointers

; the floor's, sky's or backdrop's tables have new colours, or are others: all the copper lists need all of them again. Changes a0
colours_changed:
	lea	copper_a+(copper_head_end-copper_head),a0
	bsr.s	.all
	lea	copper_b+(copper_head_end-copper_head),a0
	bsr.s	.all
	lea	copper_c+(copper_head_end-copper_head),a0
.all:
	move.w	#FLOOR_LINES,COLOURS_WRONG(a0)
	clr.w	SKY_LINES(a0)
	clr.w	BACKDROP_AT(a0)
	rts

; the three colours at the top of the sky. a0 = them. Changes a1
set_top_colours:
	lea	copper_a+2,a1
	bsr.s	.list
	lea	copper_b+2,a1
	bsr.s	.list
	lea	copper_c+2,a1
.list:
	move.w	(a0),ch_band0-copper_head(a1)
	move.w	2(a0),ch_band1-copper_head(a1)
	move.w	4(a0),ch_band2-copper_head(a1)
	rts

; the back buffer is ready to be shown when its turn comes. The blitter must have finished
show_back_buffer:
	addq.w	#1,buffers_ready
	rts

; get the next back buffer: wait until one is free, if there are two that have not been shown yet. With IDLE_WORK the game has an idle_work, which does a little of something while it waits and changes nothing: a5-a6
; are as in game_update. Changes d0-d2/a0
next_buffer:
	cmp.w	#2,buffers_ready
	blt.s	.free
	ifd	IDLE_WORK
	bsr	idle_work
	endc
	bra.s	next_buffer
.free:
	move.w	back_number,d0
	bsr.s	after_buffer
	move.w	d0,back_number
	movem.l	(a0),d0-d2
	movem.l	d0-d2,back_buffer
	rts

; work that can wait: is this a good time for it? It is if the update before this one is still waiting to be shown, so that there is more than a fiftieth of a second for this one. If not, it is put off, but not
; more than WAIT_MOST times altogether, and made up for later. out: d0.w = how many shares of it to do now: 0 to 2. Changes nothing else
WAIT_MOST	equ	12
spare_time:
	moveq	#1,d0
	tst.w	buffers_ready
	beq.s	.hurry
	tst.w	put_off
	beq.s	.done
	subq.w	#1,put_off
	moveq	#2,d0
.done:
	rts
.hurry:
	cmp.w	#WAIT_MOST,put_off
	bge.s	.done
	addq.w	#1,put_off
	moveq	#0,d0
	rts
put_off:	dc.w	0

; d0.w = the number, * 12, of the buffer after d0. out: a0 = its entry
after_buffer:
	add.w	#12,d0
	cmp.w	#3*12,d0
	blt.s	.same_round
	moveq	#0,d0
.same_round:
	lea	buffer_a(pc,d0.w),a0
	rts
buffer_a:	dc.l	screen_a,clear_list_a,copper_a
buffer_b:	dc.l	screen_b,clear_list_b,copper_b
buffer_c:	dc.l	screen_c,clear_list_c,copper_c

; level 3: the vertical blank, and the blitter while it is clearing. The copper starts every frame with copper_first, which
; waits for SWITCH_LINE and then goes to the list in COP2LC. So there is time to choose one, and the CPU never has to restart the copper. Doing that
; while the blitter is working can send its blit to a wrong address
vblank_irq:
	movem.l	d0/a0/a6,-(sp)			; (it comes a dozen times in each update, nearly always for a blit)
	lea	CUSTOM,a6
	move.w	INTREQR(a6),d0
	btst	#6,d0				; a blit has finished,
	beq.s	.no_blit
	tst.b	clearing			; and it was one of those that clear the back buffer
	beq.s	.no_blit
	move.w	#$0040,INTREQ(a6)
	bsr	clear_step			; (changes d0)
	move.w	INTREQR(a6),d0
.no_blit:
	btst	#5,d0
	bne.s	.vblank
	movem.l	(sp)+,d0/a0/a6
	rte
.vblank:
	movem.l	d1-d5,-(sp)
	move.w	#$0020,CUSTOM+INTREQ
	move.w	#$0020,CUSTOM+INTREQ		; twice, for a fast processor
	addq.w	#1,vblank_count
	ifd	HOLD_FRAMES
	addq.w	#1,frame_held
	move.w	frame_least(pc),d0		; the one that is shown stays for so long at least. To the game it is as if there was nothing new
	cmp.w	frame_held(pc),d0
	bgt.s	.late
	endc
	tst.w	buffers_ready
	beq.s	.late
	move.l	CUSTOM+VPOSR,d0			; a big blit can hold the CPU up for longer than that: next time, then
	and.l	#$1ff00,d0
	cmp.l	#(SWITCH_LINE-1)<<8,d0
	bcc.s	.late
	subq.w	#1,buffers_ready
	ifd	HOLD_FRAMES
	clr.w	frame_held
	endc
	move.w	front_number,d0
	bsr	after_buffer
	move.w	d0,front_number
	move.l	8(a0),CUSTOM+COP2LCH
	bra.s	.music
.late:
	addq.w	#1,vblanks_late
.music:
	ifd	MUSIC
	bsr	music_tick
	endc
	movem.l	(sp)+,d1-d5
	movem.l	(sp)+,d0/a0/a6
	rte

front_copper:	dc.l	0				; only while starting
back_buffer:	dc.l	0				; these three must stay together and in this order
back_clear:	dc.l	0
back_copper:	dc.l	0
front_number:	dc.w	0				; in the table above, * 12
back_number:	dc.w	12
buffers_ready:	dc.w	0				; drawn, but not shown yet
vblanks_late:	dc.w	0				; when there was nothing new to show
vblank_count:	dc.w	0
	ifd	HOLD_FRAMES
frame_least:	dc.w	1				; a game can set this: 2 for a steady 25 pictures a second
frame_held:	dc.w	0
	endc
