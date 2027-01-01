; rich.s - 25 pictures a second in place of 50, and more to see on each of them: one of the options
;
; Each picture stays for two fiftieths at least, so there is twice the time to draw it. It is spent on:
;
; - more objects beside the road between the others, with none left out (thin in stages.s). Not as many as there is room for: EXTRAS_OUT in stages.s
; - gateways and landmarks on a slow machine as well, if it has the memory. They take the room of the rivals from the side
; - gateways closer together on a fast machine (over.s), and bridges with everything on them
;
; The race is the same: it goes on by the fiftieth, and what is on the road is in the same places.

RICH_SPACE	equ	480				; from one gateway to the next

; has the option been changed? The title is the time for it, when nothing is being loaded. Changes d0-d3/a0-a2
rich_update:
	move.b	rich,d0
	cmp.b	rich_now(pc),d0
	beq.s	.done
	tst.w	phase
	bne.s	.done
	tst.w	set_loading
	bpl.s	.done
	move.b	d0,rich_now
	moveq	#1,d1
	tst.b	d0
	beq.s	.fast
	moveq	#2,d1
.fast:
	move.w	d1,frame_least
	bsr	rich_objects
	move.w	tiers_wanted,-(sp)
	clr.l	turned_area
	bsr	find_spare_memory
	move.w	(sp)+,d0
	cmp.w	tiers_wanted,d0
	beq.s	.done				; the same is in memory either way
	clr.l	turned_rivals
	move.w	#-1,set_loaded			; all of it again
.done:
	rts

; the extra objects, or not. Those are the last in the list from now on, whatever the order was, and nothing is there yet. Changes d0-d1/a0-a1
rich_objects:
	moveq	#0,d0
	tst.b	rich_now
	beq.s	.known
	moveq	#EXTRAS_SLOW,d0
	tst.b	fast_machine
	beq.s	.known
	moveq	#EXTRAS,d0
.known:
	move.w	d0,extras_used
	add.w	#EXTRA_AT,d0
	move.w	d0,objects_used
	lea	objects,a0
	lea	draw_order,a1
	moveq	#OBJECTS-1,d1
.object:
	move.l	a0,(a1)+
	lea	OBJECT(a0),a0
	dbra	d1,.object
	lea	objects+OBJECT*EXTRA_AT,a0
	lea	hit_half+HITS*2,a1
	moveq	#EXTRAS-1,d1
.hide:
	clr.l	ob_ladder(a0)
	clr.w	moves-hit_half(a1)
	move.w	#-1,(a1)+
	lea	OBJECT(a0),a0
	dbra	d1,.hide
	rts

; two pictures wait to be shown, so there is time that nobody needs: at 25 a second most of a set is unpacked in it, and its masks are made, a little at a time. Changes nothing else
idle_work:
	tst.b	rich_now
	beq.s	.none
	tst.w	set_loading
	bmi.s	.none
	tst.w	disk_state
	bne.s	.none
	movem.l	d0-d7/a0-a5,-(sp)
	move.l	unpack_now,-(sp)
	lsr.w	unpack_now+2
	tst.l	set_left
	beq.s	.masks
	move.l	unpack_now,d7
	bsr	unpack_some
	move.l	d0,set_left
	bra.s	.enough
.masks:
	tst.b	masks_begun
	beq.s	.enough
	tst.w	masks_left
	beq.s	.enough
	bsr	make_masks
.enough:
	move.l	(sp)+,unpack_now
	movem.l	(sp)+,d0-d7/a0-a5
.none:
	rts

objects_used:	dc.w	EXTRA_AT
extras_used:	dc.w	0
rich_now:	dc.b	0				; what the game does; rich is what the option says
	even
