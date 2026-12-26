; display.s - the copper list, double buffering and the vertical blank interrupt

; in: a6 = CUSTOM
display_on:
	move.l	#screen_b,back_buffer
	move.l	#clear_list_b,back_clear
	move.l	#screen_a,front_buffer
	move.l	#clear_list_a,front_clear
	move.l	front_buffer,d0
	bsr	set_plane_pointers

	lea	palette+2,a0			; colour 0 belongs to the copper
	lea	COLOR00+2(a6),a1
	moveq	#15-1,d0
.colour:
	move.w	(a0)+,(a1)+
	dbra	d0,.colour

	move.w	#$0020,BEAMCON0(a6)		; PAL, on ECS and AGA. Nothing on OCS, nor are the next three
	move.w	#0,FMODE(a6)
	move.w	#$0c00,BPLCON3(a6)
	move.w	#$0011,BPLCON4(a6)
	move.w	#0,BPLCON1(a6)
	move.w	#0,BPLCON2(a6)
	move.l	#$2c812cc1,DIWSTRT(a6)
	move.l	#$003800d0,DDFSTRT(a6)
	move.w	#SCREEN_ROW-SCREEN_WORDS*2,BPL1MOD(a6)	; to the same plane of the next line
	move.w	#SCREEN_ROW-SCREEN_WORDS*2,BPL2MOD(a6)

	move.l	vector_base,a0
	move.l	#vblank_irq,$6c(a0)
	move.l	#copper_list,COP1LCH(a6)
	move.w	d0,COPJMP1(a6)
	move.w	#$7fff,DMACON(a6)
	move.w	#$87c0,DMACON(a6)		; bitplanes, copper, blitter; the blitter goes before the CPU
	move.w	#$c020,INTENA(a6)
	rts

; point the copper list at a buffer. in: d0 = buffer. Changes d0-d1/a0
set_plane_pointers:
	add.l	#GUARD_WORDS*2,d0
	lea	copper_planes+2,a0
	moveq	#PLANES-1,d1
.plane:
	move.w	d0,4(a0)
	swap	d0
	move.w	d0,(a0)
	swap	d0
	add.l	#PLANE_ROW,d0
	addq.l	#8,a0
	dbra	d1,.plane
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

; level 3. The copper waits for line $1c before it loads the plane pointers, so there is time to change them
vblank_irq:
	movem.l	d0-d2/a0,-(sp)
	btst	#5,CUSTOM+INTREQR+1
	beq.s	.done
	addq.w	#1,vblank_count
	tst.b	swap_wanted
	beq.s	.done
	movem.l	front_buffer,d0-d1
	move.l	back_buffer,front_buffer
	move.l	back_clear,front_clear
	movem.l	d0-d1,back_buffer
	move.l	front_buffer,d0
	bsr	set_plane_pointers
	sf	swap_wanted
.done:
	move.w	#$0070,CUSTOM+INTREQ
	move.w	#$0070,CUSTOM+INTREQ		; twice, for a fast processor
	movem.l	(sp)+,d0-d2/a0
	rte

front_buffer:	dc.l	0
front_clear:	dc.l	0			; must follow front_buffer
back_buffer:	dc.l	0
back_clear:	dc.l	0			; must follow back_buffer
vblank_count:	dc.w	0
swap_wanted:	dc.b	0
	even
