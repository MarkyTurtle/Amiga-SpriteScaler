; display.s - the copper list, double buffering and the vertical blank interrupt

; in: a6 = CUSTOM
display_on:
	lea	buffer_a,a0
	lea	front_buffer,a1
	moveq	#6-1,d0
.buffers:
	move.l	(a0)+,(a1)+
	dbra	d0,.buffers
	move.l	#screen_a,d2
	lea	copper_a,a1
	bsr	build_copper
	move.l	#screen_b,d2
	lea	copper_b,a1
	bsr	build_copper
	bsr	update_floor			; both lists need a floor before they are shown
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
	move.w	#$0c00,BPLCON3(a6)
	move.w	#$0011,BPLCON4(a6)
	move.w	#0,BPLCON1(a6)
	move.w	#$0024,BPLCON2(a6)		; sprites, then the front playfield, then the floor
	move.l	#$2c812cc1,DIWSTRT(a6)
	move.l	#$003000d0,DDFSTRT(a6)
	move.w	#SCREEN_MOD,BPL1MOD(a6)

	move.l	#vblank_irq,$6c.w
	move.l	front_copper,COP1LCH(a6)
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
	bra	set_floor_pointers

; the floor's, sky's or backdrop's tables have new colours, or are others: both copper lists need all of them again. Changes a0
colours_changed:
	lea	copper_a+(copper_head_end-copper_head),a0
	bsr.s	.all
	lea	copper_b+(copper_head_end-copper_head),a0
.all:
	move.w	#FLOOR_LINES,COLOURS_WRONG(a0)
	clr.w	SKY_LINES(a0)
	clr.w	BACKDROP_AT(a0)
	rts

; the three colours at the top of the sky. a0 = them. Changes d0/a0-a2
set_top_colours:
	lea	copper_a+(ch_top-copper_head+6),a1
	lea	copper_b+(ch_top-copper_head+6),a2
	moveq	#3-1,d0
.band:
	move.w	(a0),(a1)
	move.w	(a0)+,(a2)
	addq.l	#8,a1
	addq.l	#8,a2
	dbra	d0,.band
	rts

; show the back buffer from the next vertical blank. The blitter must have finished
show_back_buffer:
	st	swap_wanted
	rts

; wait until the buffers have changed places
wait_for_swap:
	tst.b	swap_wanted
	bne.s	wait_for_swap
	rts

; level 3: the vertical blank, and the blitter while it is clearing. Every copper list waits for line $1c before it does anything, so there is time to change to the other one
vblank_irq:
	movem.l	d0-d5/a0/a6,-(sp)
	btst	#6,CUSTOM+INTREQR+1		; a blit has finished,
	beq.s	.no_blit
	tst.b	clearing			; and it was one of those that clear the back buffer
	beq.s	.no_blit
	move.w	#$0040,CUSTOM+INTREQ
	bsr	clear_step
.no_blit:
	btst	#5,CUSTOM+INTREQR+1
	beq.s	.done
	move.w	#$0020,CUSTOM+INTREQ
	move.w	#$0020,CUSTOM+INTREQ		; twice, for a fast processor
	addq.w	#1,vblank_count
	tst.b	swap_wanted
	beq.s	.done
	movem.l	front_buffer,d0-d5
	exg	d0,d3
	exg	d1,d4
	exg	d2,d5
	movem.l	d0-d5,front_buffer
	move.l	d2,CUSTOM+COP1LCH
	move.w	d0,CUSTOM+COPJMP1
	sf	swap_wanted
.done:
	movem.l	(sp)+,d0-d5/a0/a6
	rte

; these six must stay together and in this order
front_buffer:	dc.l	0
front_clear:	dc.l	0
front_copper:	dc.l	0
back_buffer:	dc.l	0
back_clear:	dc.l	0
back_copper:	dc.l	0
buffer_a:	dc.l	screen_a,clear_list_a,copper_a
buffer_b:	dc.l	screen_b,clear_list_b,copper_b
vblank_count:	dc.w	0
swap_wanted:	dc.b	0
	even
