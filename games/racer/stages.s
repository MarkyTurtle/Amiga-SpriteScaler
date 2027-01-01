; stages.s - a race from one place to another, against the clock, and a short last stage to the finish. The places are a tree: each has two ways on
;
; What a stage looks like - colours, horizon, scenery - is a set, made by make_stages.py. Only one is in memory, in set_area. Towards the end of a
; stage nothing new appears beside the road. When the last of it has gone past, the next set is loaded over it, in the background
; (engine/src/disk.s, and unpack.s: it is packed, and loaded into the end of the memory that it is unpacked to), while the bike goes on past the checkpoint. The colours come first. They change over in four steps once the bike is
; across the line, and the picture on the horizon is changed while it is the same colour as the sky. The scenery starts again when all of it is there. If the disk
; is slow there is an empty road for longer, and nothing else happens.
;
; Machines with memory to spare then load more of the scenery, and if they are fast too a kit of blocks for large things: tiers_wanted. Those have patterns of their own, with everything in them.
; A gateway across the road (over.s) and a landmark beside it are made from the kit.
;
; In the middle of a stage the scenery changes too: a set has two patterns. That takes no loading.
;
; phase:	PHASE_TITLE	the camera goes along the first stage by itself, back to its start before the end of it
;		PHASE_START	on the grid, waiting for the lights: ceremony.s
;		PHASE_RACE	until the time runs out or the last line is crossed
;		PHASE_LATE	the bike slows down and stops, then the title again; unless it gets over the next line first
;		PHASE_FINISHED	it goes on to the podium by itself: ceremony.s
;		PHASE_CEREMONY	the cup, then the title again

PHASE_TITLE	equ	0
PHASE_START	equ	1
PHASE_RACE	equ	2
PHASE_LATE	equ	3
PHASE_FINISHED	equ	4
PHASE_CEREMONY	equ	5
MOVE_TIME	equ	9				; fiftieths between the two pictures of what moves

QUIET		equ	4200				; no scenery for this long before a checkpoint: the fork is where it ends,
FINAL_QUIET	equ	7600				; and this long in the last stage, because the finish needs its crowds back after the fork,
LEAD		equ	600				; and none of the next stage's until this far beyond it
FADE_TIME	equ	6				; fiftieths for each step of the colours
UNPACK		equ	1024				; bytes of a set to unpack at a time
PICTURE_LINES	equ	8				; of the horizon, copied at a time
MESSAGE_TIME	equ	100
END_TIME	equ	150
MESSAGE_Y	equ	92
MSG_CHECKPOINT	equ	0				; frames of words.png
MSG_LATE	equ	1
MSG_FINISH	equ	2
BACKDROP_BYTES	equ	64				; a line of a plane in a set. On the screen it is there twice

; is there memory for more scenery, and is the machine fast enough for large things? Called at the start. Changes d0-d2/a0-a1
find_spare_memory:
	bsr	name_machine
	move.l	spare_chip,d0
	addq.l	#7,d0
	and.w	#$fff8,d0
	move.l	d0,more_area
	add.l	#MORE_SIZE,d0
	move.l	d0,huge_area
	move.l	#UNPACK,unpack_now
	move.b	rich_now,big_things		; with time for them every machine has the large things
	moveq	#0,d1
	move.l	spare_chip+4,d0
	subq.l	#8,d0
	cmp.l	#MORE_SIZE,d0
	blt	.known
	moveq	#1,d1
	btst	#1,processor			; a 68020 or better,
	bne	.fast
	cmp.w	#FAST_MACHINE,machine_time	; or an accelerator that Kickstart does not know
	bge	.not_fast
.fast:
	move.l	#UNPACK*4,unpack_now
	st	fast_machine
	st	big_things
.not_fast:
	tst.b	big_things			; what a slow machine would not draw it need not load
	beq	.known
	cmp.l	#MORE_SIZE+HUGE_SIZE,d0
	blt	.known
	moveq	#2,d1
.known:
	move.w	d1,tiers_wanted
	move.l	huge_area,a0			; the rivals from the side: where the large things would be, or after everything else
	cmp.w	#2,d1
	bne	.beside
	add.l	#HUGE_SIZE,a0
	move.l	#MORE_SIZE+HUGE_SIZE+TURNED_SIZE,d2
	tst.b	aga
	beq	.room
	add.l	#WIDE_SIZE,a0
	add.l	#WIDE_SIZE,d2
	bra	.room
.beside:
	move.l	#MORE_SIZE+TURNED_SIZE,d2
	tst.w	d1
	beq	.no_room
.room:
	cmp.l	d2,d0
	blt	.no_turned
	move.l	a0,turned_area
	bra	.used
.no_turned:
	sub.l	#TURNED_SIZE,d2
.used:						; and what is left is for sizes in between: finer.s
	tst.b	aga
	beq	.no_wide
	cmp.l	#MORE_SIZE+HUGE_SIZE+WIDE_SIZE,d2
	bge	.no_wide
	move.l	#MORE_SIZE+HUGE_SIZE+WIDE_SIZE,d2
.no_wide:
	movem.l	d0-d1/a0,-(sp)
	move.l	d2,d1
	bsr	fine_setup
	movem.l	(sp)+,d0-d1/a0
.no_room:
	tst.b	aga				; wide sprites?
	beq	.old_chips
	sub.l	#MORE_SIZE+HUGE_SIZE+WIDE_SIZE,d0
	bmi	.old_chips
	tst.l	wide_area
	bne	.old_chips			; (they are there)
	movem.l	d2-d6/a2-a5,-(sp)
	move.l	huge_area,a0
	add.l	#HUGE_SIZE,a0
	bsr	wide_setup
	movem.l	(sp)+,d2-d6/a2-a5
.old_chips:
	rts

; back to the start. d0.w = phase. Changes d0-d2/a0-a2
stages_reset:
	move.w	d0,phase
	clr.w	stage
	clr.w	place
	clr.w	turned_before
	clr.w	split_side
	bsr	fork_reset
	move.w	#QUIET,quiet
	clr.l	travelled
	clr.l	over_from
	clr.l	signs_from
	clr.l	race_time
	clr.w	message_time
	clr.w	end_time
	clr.l	overlays+2*OVERLAY+ov_entry
	move.l	stage_table,d0
	move.l	d0,checkpoint
	lsr.l	#1,d0
	move.l	d0,half_way
	move.w	stage_table+4,time_left
	bsr	reset_objects
	bsr	pattern_start
; fill the road, if the scenery is there
	bsr	rich_objects
	moveq	#0,d3
	lea	objects,a0
	lea	hit_half,a1
	moveq	#SCENERY-1,d2
.object:
	clr.l	ob_ladder(a0)
	move.w	#-1,(a1)
	clr.w	moves-hit_half(a1)
	tst.w	set_loaded
	bne	.empty
	bsr	new_scenery
.empty:
	lea	OBJECT(a0),a0
	addq.l	#2,a1
	dbra	d2,.object
	lea	objects+OBJECT*EXTRA_AT,a0
	lea	hit_half+HITS*2,a1
	cmp.w	#-2,d3				; and the extra ones, the second time
	beq	.filled
	moveq	#-2,d3
	move.w	extras_used,d2
	beq	.filled
	subq.w	#1,d2
	bra	.object
.filled:
	rts

; everything there is to do each time. in: d4.w = distance the player has gone, d5.w = in how many fiftieths. a6 = CUSTOM
; Changes everything but d4-d5/a6
stages_update:
	movem.w	d4-d5,-(sp)
	moveq	#0,d0
	move.w	d4,d0
	add.l	d0,travelled
	move.w	phase,d0
	bne	.race
	move.l	checkpoint,d0			; the title: round and round
	sub.l	#QUIET,d0
	cmp.l	travelled,d0
	bgt	.go_on
	clr.l	travelled
	bsr	track_restart
	bra	.go_on
.race:
	cmp.w	#PHASE_START,d0
	bne	.off
	bsr	start_update
	bra	.go_on
.off:
	cmp.w	#PHASE_FINISHED,d0
	bge	.finish
	cmp.w	#PHASE_RACE,d0
	bne	.line				; too late, but the bike may still roll over the line, and then the race goes on
	moveq	#0,d0
	move.w	d5,d0
	add.l	d0,race_time
	tst.b	cheat
	bne	.in_time
	sub.w	d0,time_left
	bgt	.in_time
	clr.w	time_left
	move.w	#PHASE_LATE,phase
	moveq	#MSG_LATE,d0
	bsr	show_message
	bra	.go_on
.in_time:
.line:
	move.l	travelled,d0			; across the line?
	add.l	#HIT_Z,d0
	cmp.l	checkpoint,d0
	blt	.not_there
	move.w	#PHASE_RACE,phase		; (it may have been too late, but not any more)
	clr.w	end_time
	move.w	stage,d0
	cmp.w	#PLACES,next_place		; is there anything after it?
	bne	.next_stage
	moveq	#PHASE_FINISHED,d0
	move.w	d0,phase
	bsr	split_reached
	moveq	#MSG_FINISH,d0
	bsr	show_message
	bra	.go_on
.finish:
	bsr	finish_update
	tst.w	d0
	beq	.go_on
	bra	.to_title
.next_stage:
	addq.w	#1,d0
	move.w	d0,stage
	moveq	#PHASE_RACE,d0
	bsr	split_reached
	sf	fork_passed
	move.w	next_place,d0
	move.w	d0,place
	lea	trail,a0
	move.w	stage,d1
	move.b	d0,(a0,d1.w)
	move.w	#QUIET,quiet
	cmp.w	#FINAL_PLACE,d0
	bne	.not_final
	move.w	#FINAL_QUIET,quiet
.not_final:
	mulu	#6,d0
	lea	stage_table,a0
	add.w	d0,a0
	move.l	(a0)+,d0
	add.l	d0,checkpoint
	lsr.l	#1,d0
	neg.l	d0
	add.l	checkpoint,d0
	move.l	d0,half_way
	move.w	(a0),d0
	add.w	d0,time_left
	moveq	#MSG_CHECKPOINT,d0
	bsr	show_message
	bra	.go_on
.not_there:
	cmp.w	#PHASE_LATE,phase
	bne	.go_on
	tst.w	speed				; standing still for a while, then the title
	bne	.go_on
	tst.w	crash
	bne	.go_on
	add.w	d5,end_time
	cmp.w	#END_TIME,end_time
	blt	.go_on
.to_title:
	movem.w	(sp)+,d4-d5
	moveq	#0,d4
	movem.w	d4-d5,-(sp)
	move.w	phase,result
	move.w	stage,result_stage
	move.l	race_time,result_time
	bsr	keep_score
	bsr	map_after_race
	sf	playing
	move.w	#-1,player_image
	move.w	#START_SPEED,speed
	clr.w	lean
	clr.w	camera_x
	clr.l	across
	bsr	crash_reset
	bsr	ceremony_reset
	bsr	track_reset
	moveq	#PHASE_TITLE,d0
	bsr	stages_reset
.go_on:
	tst.w	tiers_wanted
	bpl	.memory_known
	bsr	find_spare_memory
.memory_known:
	bsr	rich_update
	bsr	fork_update
	bsr	find_road_x
	bsr	split_update
	movem.w	(sp),d4-d5
	bsr	works_update
	clr.w	look_wanted			; tunnel.s, storm.s and fog.s change these, if there is one
	move.w	#Z_FAR,view_far
	move.l	#MAX_X*256,max_across
	sf	no_scenery
	bsr	tunnel_update
	bsr	bridge_update
	bsr	over_update
	movem.w	(sp),d4-d5
	bsr	hazard_update
	movem.w	(sp),d4-d5
	bsr	storm_update
	bsr	fog_update
	bsr	load_sets
	bsr	fine_update
	bsr	coast_update
	bsr	glint_update
	movem.w	(sp),d4-d5			; (all of that uses them)
	bsr	change_colours
	bsr	weather_update
	movem.w	(sp),d4-d5
	bsr	place_scenery
	movem.w	(sp),d4-d5
	bsr	move_scenery
	bsr	coast_sail
	movem.w	(sp),d4-d5
	bsr	place_line

	tst.w	message_time
	beq	.no_message
	movem.w	(sp),d4-d5
	sub.w	d5,message_time
	bgt	.no_message
	clr.w	message_time
	clr.l	overlays+2*OVERLAY+ov_entry
.no_message:
	movem.w	(sp)+,d4-d5
	rts

; d0.w = which. Changes d0/a0
show_message:
	lsl.w	#5,d0				; * LADDER_ENTRY
	lea	words_frames,a0
	add.w	d0,a0
	move.l	a0,overlays+2*OVERLAY+ov_entry
	move.w	#SCREEN_W/2,overlays+2*OVERLAY+ov_x
	move.w	#MESSAGE_Y,overlays+2*OVERLAY+ov_y
	move.w	#MESSAGE_TIME,message_time
	rts

; --- the disk

; which set should there be, and is it? Changes d0-d7/a0-a4
load_sets:
	move.w	place,d2
	tst.w	phase
	beq	.this_one
	move.l	checkpoint,d0
	moveq	#0,d1
	move.w	quiet,d1
	sub.l	d1,d0
	cmp.l	travelled,d0
	bgt	.this_one
	cmp.w	#PLACES,next_place		; (fork_update has just seen to that)
	beq	.this_one			; the race ends here
	move.w	next_place,d2
.this_one:
	tst.b	map_wanted			; or the map, which comes after the last of them
	beq	.a_place
	moveq	#PLACES,d2
.a_place:
	cmp.w	set_loaded,d2
	beq	.any_more
	cmp.w	set_loading,d2
	beq	.service
	tst.w	scores_step			; the disk is busy
	bne	.scores
	tst.w	fade_step			; the old one may still be needed for its picture
	bne	.service
	tst.w	look_shown			; and the set's other colours are about to go
	beq	.main_look
	clr.w	look_shown
	lea	colours_new,a0
	bsr	use_colours
.main_look:
	move.w	d2,set_loading
	move.w	#-1,set_loaded
	sf	colours_here
	bsr	rich_objects
	lea	objects,a0
	lea	hit_half,a1
	moveq	#SCENERY-1,d0
.hide:
	clr.l	ob_ladder(a0)
	clr.w	moves-hit_half(a1)
	move.w	#-1,(a1)+
	lea	OBJECT(a0),a0
	dbra	d0,.hide
	clr.w	tiers_loaded
	clr.w	tier_loading
	clr.l	over_ladder
	bsr	fine_stop
	lea	set_places(pc),a1
	lea	set_area,a2
.load:
	sf	masks_begun
	move.w	d2,d0
	lsl.w	#4,d0
	add.w	d0,a1
	move.l	a1,set_place
	move.w	(a1),d0
	move.w	sp_tracks(a1),d1
	move.l	a2,a0
	add.l	sp_to(a1),a0
	bsr	disk_load
	move.l	a2,loading_to
	move.l	a2,a0
	add.l	sp_from(a1),a0
	move.l	sp_size(a1),d0
	move.l	d0,set_left
	move.l	a2,a1
	bsr	unpack_start
	bra	.service

; the set for this place is there. Is there memory for more of its scenery, and is that there as well?
.any_more:
	tst.w	set_loading
	bpl	.service
	tst.w	scores_step
	bne	.scores
	move.w	tiers_loaded,d0
	cmp.w	tiers_wanted,d0
	bge	.turned
	lea	more_places(pc),a1
	move.l	more_area,a2
	tst.w	d0
	beq	.first_tier
	lea	huge_places(pc),a1
	move.l	huge_area,a2
.first_tier:
	move.w	d2,d1
	lsl.w	#4,d1
	tst.w	sp_tracks(a1,d1.w)
	beq	.turned				; not for this one
	addq.w	#1,d0
	move.w	d0,tier_loading
	move.w	d2,set_loading
	bra	.load
.turned:					; then the rivals from the side, once
	tst.l	turned_area
	beq	.scores
	tst.l	turned_rivals
	bne	.scores
	lea	turned_place(pc),a1
	move.l	turned_area,a2
	move.w	#TIER_TURNED,tier_loading
	move.w	d2,set_loading
	moveq	#0,d2
	bra	.load
.scores:					; nothing to load: what about the high scores?
	bsr	scores_disk
.service:
	bsr	disk_service
	tst.w	set_loading
	bmi	.done
	tst.w	disk_state
	bne	.done
	tst.l	set_left
	beq	.unpacked
	bsr	spare_time
	move.w	d0,d7
	beq	.done
	mulu	unpack_now+2,d7			; (it is less than 65536)
	bsr	unpack_some
	move.l	d0,set_left
.unpacked:
	cmp.w	#PLACES,set_loading
	bne	.a_set
	tst.l	set_left
	bne	.done
	moveq	#-1,d0				; the map: it is shown now, and then the set for the title has to be loaded
	move.w	d0,set_loading
	bra	show_map
.a_set:
	tst.b	colours_here
	bne	.rest
	move.l	set_place(pc),a0		; the colours and the picture come first
	move.l	sp_size(a0),d0
	sub.l	set_left,d0
	cmp.l	#SET_EARLY,d0
	blt	.done
	tst.w	fade_step
	bne	.done
	bsr	keep_colours
	move.w	set_loading,colours_of
	st	colours_here
	bra	.done
.rest:
	tst.l	set_left
	bne	.done
	tst.b	masks_begun
	bne	.masks
	st	masks_begun
	move.l	loading_to,a0			; all there. The images' addresses are from the start of the set
	move.l	a0,d1
	move.w	set_entries(a0),masks_left
	move.l	set_ladders(a0),d0
	add.l	d1,d0
	move.l	d0,masks_at
	clr.w	mask_lines
	sf	in_order
	clr.l	mask_before
	move.w	set_entries(a0),d0
	subq.w	#1,d0
	add.l	set_ladders(a0),a0
.address:
	add.l	d1,le_image(a0)
	tst.l	le_mask(a0)
	beq	.no_mask
	add.l	d1,le_mask(a0)
.no_mask:
	lea	LADDER_ENTRY(a0),a0
	dbra	d0,.address
	bra	.done
.masks:						; then their masks have to be made
	bsr	make_masks
	tst.w	masks_left
	bne	.done
	move.l	loading_to,a0
	move.l	set_over(a0),d0			; the gateway
	beq	.no_gateway
	tst.l	over_ladder
	bne	.no_gateway
	add.l	a0,d0
	move.l	d0,over_ladder
.no_gateway:
	cmp.w	#TIER_TURNED,tier_loading
	bne	.scenery
	move.w	#-1,set_loading
	move.w	tiers_loaded,tier_loading
	move.l	loading_to,a0
	add.l	#TURNED_FIRST,a0
	move.l	a0,turned_rivals
	rts
.scenery:
	move.w	set_loading,set_loaded
	move.w	#-1,set_loading
	move.w	tier_loading,tiers_loaded
	beq	pattern_start
	bra	pattern_again
.done:
	rts

; the images come column by column, each plane from top to bottom, because they pack a quarter smaller like that, and without masks. So first each is put in order: a line at a time, in the room for its mask. Then the
; mask, which is what any of the three planes has, three times over, is made where the image was: the two change places. An image without a mask is put in order in the spare room at the end of the memory for large
; things, and copied back. Some lines each time. Changes d0-d7/a0-a5
make_masks:
	bsr	spare_time
	move.w	d0,d7
	beq	.all_done
	mulu	unpack_now+2,d7
	lsr.l	#1,d7				; d7 = how many words this time, or a few more. Putting in order counts for more
	move.l	masks_at(pc),a4
.entry:
	tst.w	masks_left
	beq	.all_done
	move.w	le_words(a4),d6			; d6 = its words,
	beq	.next				; (it is made of others)
	tst.w	mask_lines
	bne	.go_on
	tst.b	in_order
	bne	.go_on
	move.l	le_image(a4),d0
	cmp.l	mask_before(pc),d0
	bne	.go_on
	tst.l	le_mask(a4)			; the one before it again
	beq	.same
	move.l	-LADDER_ENTRY+le_image(a4),le_image(a4)
	move.l	-LADDER_ENTRY+le_mask(a4),le_mask(a4)
	bra	.same
.go_on:
	move.w	le_height(a4),d5
	move.w	mask_lines(pc),d0
	sub.w	d0,d5				; d5 = the lines still to do,
	move.w	d7,d1
	ext.l	d1
	divu	d6,d1
	tst.b	in_order
	bne	.of_a_mask
	lsr.w	#3,d1
.of_a_mask:
	addq.w	#1,d1
	cmp.w	d1,d5
	ble	.to_the_end
	move.w	d1,d5				; and those for now
.to_the_end:
	move.w	d5,d1
	mulu	d6,d1
	move.w	d0,d2				; d2 = the first of them
	mulu	le_rowbytes(a4),d0
	add.w	d5,mask_lines
	tst.b	in_order
	bne	.make_it

	lsl.l	#3,d1
	sub.l	d1,d7
	move.l	le_mask(a4),a1			; to there,
	move.l	a1,d1
	bne	.has_room
	move.l	huge_area,a1
	add.l	#HUGE_SIZE-ORDER_ROOM,a1
.has_room:
	add.l	d0,a1
	move.l	le_image(a4),a0			; from here,
	add.w	d2,a0
	move.w	le_height(a4),d3		; and from one byte of a line to the next
	move.w	d6,d4
	add.w	d4,d4
	add.w	d6,d4
	subq.w	#1,d4				; d4 = words of a line, all planes, less 1
	subq.w	#1,d5
.row:
	move.l	a0,a2
	move.w	d4,d2
.pair:
	move.b	(a2),(a1)+
	add.w	d3,a2
	move.b	(a2),(a1)+
	add.w	d3,a2
	dbra	d2,.pair
	addq.l	#1,a0
	dbra	d5,.row
	move.w	mask_lines(pc),d0
	cmp.w	le_height(a4),d0
	blt	.enough
	clr.w	mask_lines			; now it is in order
	st	in_order
	move.l	le_mask(a4),d0
	beq	.more
	move.l	le_image(a4),mask_before	; (where the ones after it still say it is)
	move.l	le_image(a4),le_mask(a4)
	move.l	d0,le_image(a4)
.more:
	tst.l	d7
	bgt	.entry
	bra	.enough

.make_it:
	sub.l	d1,d7
	move.l	le_mask(a4),d1
	beq	.copy_back
	move.l	d1,a3
	add.l	d0,a3
	move.l	le_image(a4),a0
	add.l	d0,a0
	move.w	d6,d4
	add.w	d4,d4				; d4 = bytes for a plane of a line,
	move.w	d4,d3
	add.w	d3,d3				; d3 = and for two
	lea	(a0,d4.w),a1
	lea	(a1,d4.w),a2
	lea	(a3,d4.w),a5
	subq.w	#1,d5
	subq.w	#1,d6
.line:
	move.w	d6,d2
.word:
	move.w	(a0)+,d0
	or.w	(a1)+,d0
	or.w	(a2)+,d0
	move.w	d0,(a3)+
	move.w	d0,(a5)+
	move.w	d0,-2(a5,d4.w)
	dbra	d2,.word
	add.w	d3,a0
	add.w	d3,a1
	add.w	d3,a2
	add.w	d3,a3
	add.w	d3,a5
	dbra	d5,.line
	bra	.is_it_done
.copy_back:
	move.l	huge_area,a0
	add.l	#HUGE_SIZE-ORDER_ROOM,a0
	add.l	d0,a0
	move.l	le_image(a4),a1
	move.l	a1,mask_before
	add.l	d0,a1
	mulu	d6,d5
	move.w	d5,d0
	add.w	d5,d5
	add.w	d0,d5				; d5 = words
	subq.w	#1,d5
.copy:
	move.w	(a0)+,(a1)+
	dbra	d5,.copy
.is_it_done:
	move.w	mask_lines(pc),d0
	cmp.w	le_height(a4),d0
	blt	.enough
	sf	in_order
	clr.w	mask_lines
.same:
	lea	LADDER_ENTRY(a4),a4
	subq.w	#1,masks_left
	tst.l	d7
	bgt	.entry
.enough:
	move.l	a4,masks_at
.all_done:
	rts
.next:
	clr.l	mask_before
	bra	.same
masks_at:	dc.l	0				; the LADDER_ENTRY to go on with,
mask_before:	dc.l	0				; where the image of the one before it was,
masks_left:	dc.w	0				; how many are left, with it,
mask_lines:	dc.w	0				; and how many of its lines are done
masks_begun:	dc.b	0
in_order:	dc.b	0				; not 0: the image is, and the mask is next
	even

; where each is on the disk
	rsreset
sp_track	rs.w	1
sp_tracks	rs.w	1
sp_to		rs.l	1			; where it is loaded to, from the start of its memory: its end is the end of that
sp_from		rs.l	1			; where it begins there. It is not a whole number of tracks
sp_size		rs.l	1			; and how long it is unpacked
set_places:
	SET_PLACES
	MAP_PLACE
more_places:
	MORE_PLACES
huge_places:
	HUGE_PLACES
turned_place:
	TURNED_PLACE
TIER_TURNED	equ	3
turned_area:	dc.l	0				; TURNED_SIZE bytes, or 0 if there is no room for it
set_place:	dc.l	set_places
set_left:	dc.l	0				; bytes still to unpack
loading_to:	dc.l	set_area
tier_loading:	dc.w	0				; 0: a set, 1: more scenery for it, 2: large things
tiers_loaded:	dc.w	0				; for set_loaded
tiers_wanted:	dc.w	-1				; as much as this machine can take. -1: not looked yet
more_area:	dc.l	0				; MORE_SIZE bytes of spare chip memory,
huge_area:	dc.l	0				; and HUGE_SIZE for the blocks
unpack_now:	dc.l	UNPACK

; --- the colours

; copy the new set's colours to where they will not be loaded over. Changes d0/a0-a1
keep_colours:
	lea	colours_new,a0
	lea	colours_old,a1
	move.w	#SCREEN_COLOURS/4-1,d0
.old:
	move.l	(a0)+,(a1)+
	dbra	d0,.old
	tst.b	colours_ours			; at first the engine's are still in use
	beq	.copy
	lea	colours_old,a0
	bsr	point_at_colours
.copy:
	lea	set_area+set_colours,a0
	lea	colours_new,a1
	move.w	#SCREEN_COLOURS/4-1,d0
.new:
	move.l	(a0)+,(a1)+
	dbra	d0,.new
	rts

; two colours at once: \2 becomes the middle between \1 and \2. d7 = $0eee0eee. Changes d2
MIDDLE_OF	macro
	move.l	\1,d2
	eor.l	\2,d2
	and.l	d7,d2
	lsr.l	#1,d2
	and.l	\1,\2
	add.l	d2,\2
	endm

; what is on the way from the colours at fade_from to those at fade_to: a quarter, half, or three quarters. in: d0.w = 1 to 3. out: a0 = colours_mixed. Changes d0-d7/a0-a4
mix_colours:
	move.l	#$0eee0eee,d7
	move.w	d0,d4
	move.l	fade_from,a0
	move.l	fade_to,a1
	lea	colours_mixed,a2
	move.w	#SCREEN_COLOURS/4-1,d3
.colours:
	move.l	(a0)+,d0
	move.l	(a1)+,d1
	move.l	d1,d5
	MIDDLE_OF	d0,d1
	cmp.w	#2,d4
	beq.s	.mixed
	bgt.s	.later
	MIDDLE_OF	d0,d1
	bra.s	.mixed
.later:
	MIDDLE_OF	d5,d1
.mixed:
	move.l	d1,(a2)+
	dbra	d3,.colours
	tst.b	fade_look			; (the same picture in both)
	bne	.same_picture
; but the picture on the horizon disappears into the sky, and the new one comes out of it, so that it can be changed in between
	lea	colours_mixed+sc_backdrop,a2
	lea	colours_old+sc_backdrop,a3
	cmp.w	#3,d4
	bne.s	.from_old
	lea	colours_new+sc_backdrop,a3
.from_old:
	lea	colours_old+sc_sky+SKY_BEHIND,a0
	lea	colours_new+sc_sky+SKY_BEHIND,a1
	moveq	#BACKDROP_LINES-1,d3
.line:
	moveq	#0,d1
	move.w	(a0)+,d0
	move.w	(a1)+,d1
	MIDDLE_OF	d0,d1
	moveq	#3-1,d6
.colour:
	move.w	(a3)+,d5
	move.w	d1,d0
	cmp.w	#2,d4
	beq.s	.hidden
	MIDDLE_OF	d5,d0
	and.w	#$fff,d0
.hidden:
	move.w	d0,(a2)+
	dbra	d6,.colour
	dbra	d3,.line
.same_picture:
	lea	colours_mixed,a0
	rts
EXTRA		equ	64				; in patterns: a picture from the first of the two that are for more memory,
HUGE		equ	128				; or from the second
FADE_LATEST	equ	10
SKY_BEHIND	equ	(HORIZON-FLOOR_FIRST-BACKDROP_LINES)*2	; the sky's first line with the picture in it

; a0 = SCREEN_COLOURS. Changes a0
point_at_colours:
	add.w	#sc_sky,a0
	move.l	a0,sky_table
	add.w	#sc_backdrop-sc_sky,a0
	move.l	a0,backdrop_table
	add.w	#sc_road-sc_backdrop,a0
	move.l	a0,road_floor+fl_colours
	st	colours_ours
	rts

; the whole screen in these colours. a0 = SCREEN_COLOURS. Changes d0/a0-a2
use_colours:
	move.l	a0,-(sp)
	move.l	a0,palette_at
	lea	COLOR00+2(a6),a1
	moveq	#7-1,d0
.palette:
	move.w	(a0)+,(a1)+
	dbra	d0,.palette
	bsr	set_top_colours
	move.l	(sp)+,a0
	bsr	point_at_colours
	bra	colours_changed

; go on with the change to a new stage's colours. in: d5.w = fiftieths. Changes d0-d7/a0-a4
change_colours:
	tst.w	picture_left
	bne	.picture
	move.w	fade_step,d0
	bne	.fading
	tst.b	colours_here
	beq	.done
	move.w	place,d0
	cmp.w	colours_of,d0
	bne	.done
	cmp.w	colours_shown,d0
	beq	.look
	clr.w	look_shown
	tst.w	d0
	bne	.start
	lea	colours_new,a0			; back to the first: at once
	bsr	use_colours
	clr.w	colours_shown
	move.w	#BACKDROP_LINES,picture_left
	bra	.picture

; a set can have other colours as well, for a part of its stage: from the ones to the others, or back, at once or slowly
.look:
	cmp.w	set_loaded,d0
	bne	.done
	move.w	look_wanted,d1
	cmp.w	look_shown,d1
	beq	.done
	lea	set_area,a1
	tst.l	set_look(a1)
	beq	.done
	add.l	set_look(a1),a1
	lea	colours_new,a0
	move.w	d1,look_shown
	bne	.there
	exg	a0,a1
.there:
	move.l	a0,fade_from
	move.l	a1,fade_to
	move.l	a1,a0
	move.w	look_time,fade_time
	beq	use_colours
	st	fade_look
	bra	.first_step

.start:
	move.l	#colours_old,fade_from
	move.l	#colours_new,fade_to
	move.w	#FADE_TIME,fade_time
	sf	fade_look
.first_step:
	clr.w	fade_wait
	moveq	#1,d0
	move.w	d0,fade_step
.fading:
	sub.w	d5,fade_wait
	bgt	.done
	tst.w	buffers_ready			; a good time for it? If not it can wait a little
	bne	.now
	cmp.w	#-FADE_LATEST,fade_wait
	bgt	.done
.now:
	move.w	fade_time,fade_wait
	move.w	d0,-(sp)
	move.l	fade_to,a0
	cmp.w	#FADE_STEPS,d0
	beq	.the_last
	bsr	mix_colours
.the_last:
	move.w	(sp)+,d0
	addq.w	#1,d0
	cmp.w	#FADE_STEPS,d0
	ble	.not_last
	moveq	#0,d0
	move.w	place,colours_shown
.not_last:
	move.w	d0,fade_step
	tst.b	fade_look
	bne	.same_picture
	cmp.w	#FADE_STEPS/2+1,d0
	bne	.same_picture
	move.w	#BACKDROP_LINES,picture_left	; now it does not show
.same_picture:
	bra	use_colours

.picture:
	move.w	#BACKDROP_LINES,d0
	sub.w	picture_left,d0
	mulu	#BACKDROP_BYTES*2,d0
	lea	set_area+set_picture,a0
	add.l	d0,a0
	add.l	d0,d0
	lea	road_gfx,a1
	add.l	d0,a1
	move.w	#PICTURE_LINES*FLOOR_PLANES-1,-(sp)
.line:
	movem.l	(a0)+,d0-d7
	movem.l	d0-d7,(a1)
	movem.l	d0-d7,64(a1)
	movem.l	(a0)+,d0-d7
	movem.l	d0-d7,32(a1)
	movem.l	d0-d7,96(a1)
	lea	FLOOR_ROW(a1),a1
	subq.w	#1,(sp)
	bpl	.line
	addq.l	#2,sp
	subq.w	#PICTURE_LINES,picture_left
.done:
	rts

; --- beside the road

; to the start of the first half's pattern. Changes a2
pattern_start:
	sf	second_half
; to the start of the pattern for this half. Changes a2
pattern_again:
	lea	set_area,a2
	tst.w	set_loaded
	bmi	.none
	tst.w	tiers_loaded			; the last that was loaded has everything in its patterns
	beq	.its_own
	move.l	more_area,a2
	cmp.w	#1,tiers_loaded
	beq	.its_own
	move.l	huge_area,a2
.its_own:
	tst.b	second_half
	beq	.first
	add.l	set_pattern2(a2),a2
	bra	.none
.first:
	add.l	set_pattern(a2),a2
.none:
	move.l	a2,pattern_at
	rts

; the next of the pattern becomes an object. in: a0 = OBJECT, a1 = its place in hit_half. Changes d0/a2
new_scenery:
	move.l	pattern_at,a2
	tst.w	4(a2)
	bpl	.there
	bsr	pattern_again
.there:
	cmp.w	#HUGE,4(a2)			; a landmark: only if the machine is fast
	blt	.this_one
	tst.b	half_scenery			; and there is room for it beside the gateways
	bne	.no_landmark
	tst.b	big_things
	bne	.this_one
.no_landmark:
	addq.l	#8,a2
	move.l	a2,pattern_at
	bra	new_scenery
.this_one:
	move.w	(a2)+,d0
	cmp.w	#-COAST_FLOATS/2,d0		; does it float? Then only where there is sea
	bgt	.on_land
	move.l	a2,-(sp)
	bsr	coast_there
	move.l	(sp)+,a2
	bne	.afloat
	addq.l	#6,a2
	move.l	a2,pattern_at
	clr.l	ob_ladder(a0)
	move.w	#-1,(a1)
	clr.w	moves-hit_half(a1)
	rts
.afloat:
	move.w	-2(a2),d0
	add.w	#COAST_FLOATS,d0
.on_land:
	move.w	d0,ob_x(a0)
	move.w	(a2)+,(a1)
	move.w	(a2)+,d0
	move.w	(a2)+,moves-hit_half(a1)
	move.l	a2,pattern_at
	lea	set_area,a2
	cmp.w	#EXTRA,d0
	blt	.of_the_set
	sub.w	#EXTRA,d0
	move.l	more_area,a2
	cmp.w	#HUGE-EXTRA,d0
	blt	.of_the_set
	sub.w	#HUGE-EXTRA,d0
	move.l	huge_area,a2
.of_the_set:
	mulu	#STEPS*LADDER_ENTRY,d0
	add.l	set_ladders(a2),d0
	add.l	a2,d0
	move.l	d0,ob_ladder(a0)
	rts

; what passes the player comes back at the horizon as something else, or as nothing near a checkpoint. in: d4.w = distance, which
; move_objects has still to take off. Changes d0-d3/a0-a2
place_scenery:
	moveq	#0,d3				; d3 = is there anything to see at the horizon?
	move.w	set_loaded,d1
	bmi	.known
	move.l	travelled,d0
	add.l	#Z_FAR,d0
	cmp.w	place,d1
	bne	.next_stage
	tst.b	second_half
	bne	.same_half
	cmp.l	half_way,d0
	blt	.same_half
	st	second_half
	bsr	pattern_again
.same_half:
	cmp.w	#HIDDEN_PLACE,d1
	bge	.some				; nothing to load any more
	moveq	#0,d2
	move.w	quiet,d2
	add.l	d2,d0
	cmp.l	checkpoint,d0
	blt	.some
	cmp.w	#FINAL_PLACE,d1			; the last stage's come back once the fork is past, for those who stay
	bne	.known
	tst.b	fork_passed
	beq	.known
	tst.b	fork_deciding
	bne	.known
	cmp.w	#PLACES,next_place
	bne	.known
.some:
	moveq	#1,d3
	bra	.known
.next_stage:
	sub.l	#LEAD,d0
	cmp.l	checkpoint,d0
	blt	.known
	moveq	#1,d3
.known:
	tst.b	no_scenery
	beq	.outside
	moveq	#0,d3
.outside:
	lea	objects,a0
	lea	hit_half,a1
	moveq	#0,d1				; on a slow machine some places have a little less of it,
	tst.b	big_things
	beq	.slow
	tst.b	half_scenery
	beq	.all_of_it
	move.w	#%1101101101101,d1		; and a fast one has only a third while a long row of gateways goes by
	bra	.all_of_it
.slow:
	move.w	place,d1
	add.w	d1,d1
	lea	thin(pc),a1
	move.w	(a1,d1.w),d1
	lea	hit_half,a1
	tst.w	tiers_wanted			; with chip memory only the display takes time from the CPU as well: two less
	bne	.all_of_it
	or.w	#%1000001000000,d1
.all_of_it:
	moveq	#SCENERY-1,d2
	add.w	#Z_GONE,d4
.object:
	cmp.w	ob_z(a0),d4
	ble	.next
	tst.w	d3
	beq	.nothing
	btst	d2,d1
	bne	.nothing
	bsr	new_scenery
	bra	.next
.nothing:
	clr.l	ob_ladder(a0)
	move.w	#-1,(a1)
	clr.w	moves-hit_half(a1)
.next:
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	dbra	d2,.object
	btst	#14,d1				; and the extra ones, the second time. They leave room for a long row of gateways
	bne	.all
	tst.w	extras_used
	beq	.all
	tst.b	half_scenery
	beq	.more
	moveq	#0,d3
.more:
	move.w	#EXTRAS_OUT,d1
	tst.b	fast_machine
	bne	.extras
	move.w	#EXTRAS_OUT_SLOW,d1
	move.l	#EXTRAS_FEW,d2
	move.w	place,d0
	btst	d0,d2
	beq	.extras
	move.w	#EXTRAS_OUT_FEW,d1
.extras:
	lea	objects+OBJECT*EXTRA_AT,a0
	lea	hit_half+HITS*2,a1
	move.w	extras_used,d2
	subq.w	#1,d2
	bra	.object
.all:
	rts
EXTRAS_OUT	equ	%100101010101010		; those that stay empty, so that there are 25 pictures a second with everything else as well: the last one is the first bit.
EXTRAS_OUT_SLOW	equ	%100010010010010		; Bit 14 is always there: it says that this is the second time
EXTRAS_OUT_FEW	equ	%101101101101101		; and where the large things are larger, and there are more of them:
EXTRAS_FEW	equ	1<<0|1<<2|1<<8|1<<9|1<<13|1<<16
; for each place a bit for each of the SCENERY objects that stays empty: where an A500 cannot keep up with all of them
thin:	dc.w	%0001000100010,0,%0010010010010,%0001000100010,%0000100001000,%0010010010010,0,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0010010010010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0001000100010,%0000100001000,0,0

; windmills, lamps and people: from one picture to the other and back. in: d5.w = fiftieths. Changes d0-d1/a0-a1
move_scenery:
	sub.w	d5,move_wait
	bgt	.done
	move.w	#MOVE_TIME,move_wait
	lea	objects,a0
	lea	moves(pc),a1
	moveq	#SCENERY-1,d1
.object:
	move.w	(a1),d0
	beq	.still
	neg.w	(a1)
	ext.l	d0
	add.l	d0,ob_ladder(a0)
.still:
	addq.l	#2,a1
	lea	OBJECT(a0),a0
	dbra	d1,.object
	lea	objects+OBJECT*EXTRA_AT,a0
	cmp.l	#moves+SCENERY*2,a1
	bne	.done
	lea	moves+HITS*2(pc),a1
	move.w	extras_used,d1
	subq.w	#1,d1
	bpl	.object
.done:
	rts

phase:		dc.w	PHASE_TITLE
stage:		dc.w	0				; how many are behind the player: 0 to STAGES-1
place:		dc.w	0				; which of the sets, tracks and times this one has. The order depends on the way taken: fork.s
travelled:	dc.l	0				; from the start of the race
quiet:		dc.w	QUIET				; how long before the end of this stage the fork is
checkpoint:	dc.l	STAGE_1				; where the stage ends,
half_way:	dc.l	STAGE_1/2			; and its middle
time_left:	dc.w	0				; in fiftieths
race_time:	dc.l	0
message_time:	dc.w	0
end_time:	dc.w	0
result:		dc.w	0				; how the last race ended: PHASE_LATE, PHASE_CEREMONY, or 0
result_stage:	dc.w	0
result_time:	dc.l	0
set_loaded:	dc.w	-1
set_loading:	dc.w	-1
pattern_at:	dc.l	set_area
colours_of:	dc.w	-1				; the set that colours_new is from
colours_shown:	dc.w	-1				; the engine starts with those of the first stage, but not all
fade_step:	dc.w	0				; the next, or 0
fade_wait:	dc.w	0
picture_left:	dc.w	0
fade_from:	dc.l	colours_old
fade_to:	dc.l	colours_new
fade_time:	dc.w	0				; fiftieths for each step
look_wanted:	dc.w	0				; 1: the set's other colours, set_look
look_shown:	dc.w	0				; what there is, or is on the way
look_time:	dc.w	0				; how slowly to change to what is wanted. 0: at once
fade_look:	dc.b	0
big_things:	dc.b	0				; is there time for landmarks?
fast_machine:	dc.b	0				; there always is
	even
no_scenery:	dc.b	0				; nothing new beside the road for now
	even
colours_here:	dc.b	0
colours_ours:	dc.b	0
second_half:	dc.b	0
	even
hit_half:	dcb.w	HITS+EXTRAS,-1		; half the width of what can be hit of each object. The extra ones come after HITS,
moves:		dcb.w	HITS+EXTRAS,0			; and how far from its picture the other one is, if it has two
move_wait:	dc.w	0
palette_at:	dc.l	palette+2			; the seven colours in use

	section	sets,bss
colours_old:	ds.b	SCREEN_COLOURS
colours_new:	ds.b	SCREEN_COLOURS
colours_mixed:	ds.b	SCREEN_COLOURS
	section	set_area,bss_c
set_area:	ds.b	SET_SIZE
	section	program,code
