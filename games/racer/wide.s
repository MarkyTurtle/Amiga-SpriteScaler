; wide.s - the bike and the weather on a machine with the AGA chips
;
; There a sprite can be 64 pixels wide. So the bike needs one pair and not three, and three more are free for what falls. They have nothing else to do from the top panel down to the lower one, so there
; is rain or snow all over the screen, beside the bike too, and not only above it.
;
; The panels keep narrow sprites: the copper changes the width between them (ch_wide, copper.s). A sprite's data is then in pieces of eight bytes: the first word of one says where it starts, the first word of the
; next where it ends, and each line has two of them, one for each plane. Their addresses have to be multiples of 8.
;
; Each of the three has a chain of WIDE_DROPS pictures, one below the other, all the same. A row that leaves at the bottom comes back at the top. Two sprites are near, and one further away: smaller things, that fall more slowly.
; Only the places are worked out each time. A sprite that is not one of a pair has three colours. The odd ones share the bike's sixteen, of which make_player.py keeps two pale ones in the right places for
; each; the even ones have their own (WIDE_COLOURS), as AGA can take those from anywhere.
;
; All this is in chip memory above the first 512K: wide_area.

WIDE_LINES	equ	13				; of a picture
WIDE_DROP	equ	16+WIDE_LINES*16
WIDE_SPACE	equ	16				; from one row to the next: a power of 2
WIDE_TOP	equ	WEATHER_TOP+$2c
WIDE_END	equ	PANEL_LINE+$2c			; from this raster line on the sprites belong to the lower panel
WIDE_DROPS	equ	(WIDE_END-WIDE_TOP-WIDE_LINES)/WIDE_SPACE+1
WIDE_CHAIN	equ	WIDE_DROPS*WIDE_DROP+16
WIDE_FALLS	equ	3				; sprites for the weather: the bike has two, and fetch.s leaves no more than five
WIDE_CHAINS	equ	WIDE_FALLS*WIDE_CHAIN		; for one buffer
WIDE_ROUND	equ	384				; what is blown out at the left comes back at the right: the screen and a sprite
WIDE_BIKES	equ	PLAYER_FRAMES*2*(PLAYER_LINES+1)*16
WIDE_SIZE	equ	3*WIDE_CHAINS+WIDE_BIKES

; make wide sprites of the bike's frames. in: a0 = WIDE_SIZE bytes of chip memory, at a multiple of 8. Changes d0-d5/a0-a5
wide_setup:
	move.l	a0,-(sp)
	add.l	#3*WIDE_CHAINS,a0
	lea	player_shape,a1
	lea	wide_shapes(pc),a2
	moveq	#PLAYER_FRAMES-1,d0
.frame:
	move.l	a0,(a2)+
	move.l	(a1)+,a3
	add.l	#player_gfx,a3			; a3 = six narrow ones,
	move.w	(a1)+,d1			; d1 = lines,
	move.w	(a1)+,d2
	add.w	d2,d2				; d2 = bytes from one to that of the next pair
	moveq	#2-1,d3				; the first of each pair, and then the second
.sprite:
	move.l	a3,a4
	move.w	d1,d4
	subq.w	#1,d4
.line:
	moveq	#2-1,d5
.plane:
	move.w	(a4),(a0)+
	lea	(a4,d2.w),a5
	move.w	(a5),(a0)+
	move.w	(a5,d2.w),(a0)+
	clr.w	(a0)+
	addq.l	#2,a4
	dbra	d5,.plane
	dbra	d4,.line
	clr.l	(a0)+				; and it ends
	clr.l	(a0)+
	clr.l	(a0)+
	clr.l	(a0)+
	lsr.w	#1,d2
	add.w	d2,a3
	add.w	d2,d2
	dbra	d3,.sprite
	dbra	d0,.frame
	move.l	(sp)+,wide_area
	rts

; the weather's own colours. Called before there is a display, which would change the bank of colours at the same time. in: a6 = CUSTOM. Changes d0/a0-a1
wide_colours:
	tst.b	aga
	beq	.done
	move.w	#$2c00,BPLCON3(a6)		; 32 to 63
	lea	.colours(pc),a0
	lea	COLOR00+5*2(a6),a1
	moveq	#3-1,d0
.near:
	move.w	(a0),8(a1)
	move.w	(a0)+,(a1)+
	dbra	d0,.near
	move.w	#$0c00,BPLCON3(a6)
.done:
	rts
.colours:
	dc.w	$ca6,$9ab,$eff			; sand, faint, bright

; the pictures into the chains, when the weather changes. in: d0.w = weather. Changes d0-d7/a0-a5
wide_drops:
	move.l	wide_area(pc),d1
	beq	.done
	move.l	d1,a2				; a2 = the chain
	lea	wide_kinds(pc),a3
	lsl.w	#2,d0
	lea	-8(a3,d0.w),a3			; (four words for each kind, from WEATHER_SNOW on)
	moveq	#3-1,d7
.buffer:
	moveq	#0,d6				; d6 = which of the three
	move.w	#1987,wide_seed
.chain:
	move.w	d6,d0
	add.w	d0,d0
	move.w	(a3,d0.w),d0
	lea	wide_kinds(pc),a4
	add.w	d0,a4
	move.l	a2,a5				; its first picture
	move.l	a2,a0
	move.w	#WIDE_CHAIN/4-1,d0
.clear:
	clr.l	(a0)+
	dbra	d0,.clear
	move.w	(a4)+,d5			; d5 = how many things there are in it,
	move.w	(a4)+,d4			; d4 = columns from one to the next
	moveq	#0,d3				; d3 = column
.thing:
	bsr	.random
	move.w	(a4),d1				; (how far down there is room)
	mulu	d1,d0
	swap	d0
	move.w	d0,d2				; d2 = line,
	bsr	.random
	mulu	d4,d0
	swap	d0
	add.w	d3,d0				; d0 = column
	lea	2(a4),a0
.pixel:
	move.b	(a0)+,d1			; how far to the right, -1 for the end
	bmi	.pixels_done
	ext.w	d1
	add.w	d0,d1
	move.w	d1,-(sp)
	move.b	(a0)+,d1			; how far down
	ext.w	d1
	add.w	d2,d1
	lsl.w	#4,d1
	lea	16(a2,d1.w),a1			; the line
	move.w	(sp)+,d1
	cmp.w	#64,d1
	bge	.outside
	move.b	(a0)+,-(sp)			; its colour
	movem.l	d2/d4,-(sp)
	move.w	d1,d2
	lsr.w	#3,d2
	not.w	d1
	and.w	#7,d1
	move.b	8(sp),d4
	btst	#0,d4
	beq	.not_first
	bset	d1,(a1,d2.w)
.not_first:
	btst	#1,d4
	beq	.not_second
	bset	d1,8(a1,d2.w)
.not_second:
	movem.l	(sp)+,d2/d4
	addq.l	#2,sp
	bra	.pixel
.outside:
	addq.l	#1,a0
	bra	.pixel
.pixels_done:
	add.w	d4,d3
	subq.w	#1,d5
	bne	.thing
	lea	WIDE_DROP(a5),a1		; and the others are the same
	move.w	#(WIDE_DROPS-1)*WIDE_DROP/4-1,d0
.copy:
	move.l	(a5)+,(a1)+
	dbra	d0,.copy
	lea	WIDE_CHAIN(a2),a2
	addq.w	#1,d6
	cmp.w	#WIDE_FALLS,d6
	blt	.chain
	dbra	d7,.buffer
.done:
	rts
.random:					; d0 = 0 to 65535. The same ones every time. Changes d1
	move.w	wide_seed(pc),d0
	mulu	#25173,d0
	add.w	#13849,d0
	move.w	d0,wide_seed
	and.l	#$ffff,d0
	rts

; THINGS: how many, columns for each, and lines it can be moved down. Then its pixels: right, down, colour. 1 = sand, 2 = faint, 3 = bright; for the odd sprites sand is one of the others
THINGS	macro
	dc.w	\1,64/(\1),WIDE_LINES+1-(\2)
	endm
wide_kinds:
	dc.w	snow_near-wide_kinds,snow_near-wide_kinds,snow_far-wide_kinds,snow_far-wide_kinds
	dc.w	rain_near-wide_kinds,rain_near-wide_kinds,rain_far-wide_kinds,rain_far-wide_kinds
	dc.w	sand_near-wide_kinds,sand_near_odd-wide_kinds,sand_far-wide_kinds,sand_far_odd-wide_kinds
snow_near:
	THINGS	5,3
	dc.b	1,0,3, 0,1,3, 1,1,3, 2,1,3, 1,2,3, 0,0,2, 2,0,2, 0,2,2, 2,2,2, -1
	even
snow_far:
	THINGS	6,2
	dc.b	0,0,3, 1,0,2, -1
	even
rain_near:
	THINGS	4,9
	dc.b	3,0,2, 3,1,2, 2,2,2, 2,3,2, 2,4,2, 1,5,3, 1,6,3, 0,7,3, 0,8,3, -1
	even
rain_far:
	THINGS	5,5
	dc.b	1,0,2, 1,1,2, 1,2,2, 0,3,2, 0,4,2, -1
	even
sand_near:
	THINGS	4,2
	dc.b	0,0,1, 1,0,1, 2,0,1, 3,0,1, 4,0,1, 5,0,1, 6,0,1, 7,0,1, 8,0,1, 3,1,2, 4,1,2, 5,1,2, 6,1,2, -1
	even
sand_near_odd:
	THINGS	4,2
	dc.b	0,0,2, 1,0,2, 2,0,2, 3,0,3, 4,0,3, 5,0,3, 6,0,3, 7,0,3, 8,0,3, 3,1,2, 4,1,2, 5,1,2, 6,1,2, -1
	even
sand_far:
	THINGS	5,1
	dc.b	0,0,1, 1,0,1, 2,0,1, 3,0,1, 4,0,1, -1
	even
sand_far_odd:
	THINGS	5,1
	dc.b	0,0,2, 1,0,2, 2,0,2, 3,0,2, 4,0,2, -1
	even

; it goes on. in: d0.w = lines that things near fall, now. Changes d0-d1
wide_fall:
	move.w	d0,d1				; in quarters of a line. These go round at 65536, which is a whole number of rows, and of times through the columns
	add.w	d1,d1
	add.w	d0,d1
	add.w	d1,fallen_far
	add.w	d0,d1
	add.w	d1,fallen_near
	rts
; sand goes to the left as well. in: d0.w = how far. Changes d1
wide_blow:
	move.w	blown_wide(pc),d1
	add.w	d0,d1
.round:
	sub.w	#WIDE_ROUND,d1
	bpl	.round
	add.w	#WIDE_ROUND,d1
	move.w	d1,blown_wide
	rts

; the bike, and the weather if there is any, into a copper list. Called by update_player. in: d0.w = the bike's image, a1 = list, a2 = its four moves for each sprite. Changes d0-d7/a0/a2-a5
wide_player:
	move.w	#FETCH_WIDE,ch_wide-copper_head+2(a1)	; 64 pixels,
	move.w	#$0021,ch_wide-copper_head+6(a1)	; and the even sprites' colours from 32 on
	add.w	d0,d0
	lea	player_anchors,a0
	move.w	player_x,d2
	sub.w	(a0,d0.w),d2
	add.w	#$80,d2				; d2 = left edge
	add.w	d0,d0
	lea	wide_shapes(pc),a0
	move.l	(a0,d0.w),d1			; d1 = its data
	add.w	d0,d0
	lea	player_shape+4,a0
	move.w	(a0,d0.w),d6			; d6 = lines
	move.w	player_y,d3
	add.w	#$2c,d3
	move.w	d3,d4
	sub.w	d6,d4
	bsr	.place
	move.w	d0,10(a2)
	move.w	d5,14(a2)
	move.w	d0,16+10(a2)
	or.w	#$80,d5				; attached
	move.w	d5,16+14(a2)
	move.w	d1,6(a2)
	swap	d1
	move.w	d1,2(a2)
	swap	d1
	addq.w	#1,d6
	lsl.w	#4,d6
	ext.l	d6
	add.l	d6,d1
	move.w	d1,16+6(a2)
	swap	d1
	move.w	d1,16+2(a2)
	lea	32(a2),a2

	tst.w	weather
	bne	.falling
	moveq	#4-1,d0
.not_used:
	clr.w	10(a2)
	clr.w	14(a2)
	lea	16(a2),a2
	dbra	d0,.not_used
	rts

.falling:
	move.l	wide_area(pc),a4
	cmp.l	#copper_a,a1
	beq	.buffer
	add.l	#WIDE_CHAINS,a4
	cmp.l	#copper_b,a1
	beq	.buffer
	add.l	#WIDE_CHAINS,a4
.buffer:
	moveq	#0,d7				; d7 = which of the three
.sprite:
	move.l	a4,d1				; the copper starts it
	add.l	#16,d1
	move.w	d1,6(a2)
	swap	d1
	move.w	d1,2(a2)
	move.w	fallen_near(pc),d6
	cmp.w	#2,d7
	blt	.near
	move.w	fallen_far(pc),d6
.near:
	lsr.w	#2,d6				; d6 = lines
	moveq	#WIDE_SPACE-1,d4
	and.w	d6,d4
	add.w	#WIDE_TOP,d4			; d4 = the first row's line
	lsr.w	#4,d6				; (WIDE_SPACE)
	moveq	#0,d0
	btst	#1,d7
	beq	.first_table
	moveq	#23,d0				; (the far ones begin somewhere else)
.first_table:
	sub.w	d6,d0				; each row moves down one, so what was first is now second
	and.w	#WIDE_COLUMNS-1,d0
	move.w	d0,d6				; d6 = where the first row's column is
	move.l	a4,a5
.row:
	move.w	d4,d3
	add.w	#WIDE_LINES,d3
	cmp.w	#WIDE_END,d3
	bge	.last
	lea	wide_columns(pc),a0
	move.w	d6,d0
	add.w	d0,d0
	move.w	(a0,d0.w),d2
	btst	#0,d7				; the two of a kind are half the way round apart
	beq	.one
	sub.w	#WIDE_ROUND/2,d2
.one:
	move.w	d4,d0
	lsr.w	#2,d0
	sub.w	d0,d2				; rain slants
	cmp.w	#WEATHER_SAND,weather
	bne	.column
	sub.w	blown_wide(pc),d2
.column:
	tst.w	d2
	bpl	.inside
	add.w	#WIDE_ROUND,d2
	bra	.column
.inside:
	add.w	#$80-64,d2
	bsr	.place
	move.w	d0,(a5)
	move.w	d5,8(a5)
	lea	WIDE_DROP(a5),a5
	addq.w	#1,d6
	and.w	#WIDE_COLUMNS-1,d6
	add.w	#WIDE_SPACE,d4
	bra	.row
.last:
	clr.w	(a5)				; no more
	clr.w	8(a5)
	move.w	(a4),10(a2)
	move.w	8(a4),14(a2)
	lea	16(a2),a2
	lea	WIDE_CHAIN(a4),a4
	addq.w	#1,d7
	cmp.w	#WIDE_FALLS,d7
	blt	.sprite
	clr.w	10(a2)				; the sixth
	clr.w	14(a2)
	rts

; control words. in: d2.w = column, d4.w = first raster line, d3.w = the one after the last. out: d0.w, d5.w
.place:
	moveq	#0,d5
	move.b	d3,d5
	lsl.w	#8,d5
	btst	#8,d4
	beq.s	.start_low
	addq.w	#4,d5
.start_low:
	btst	#8,d3
	beq.s	.end_low
	addq.w	#2,d5
.end_low:
	move.w	d4,d0
	lsl.w	#8,d0
	lsr.w	#1,d2
	bcc.s	.even
	addq.w	#1,d5
.even:
	move.b	d2,d0
	rts

wide_area:	dc.l	0				; 0: there are no wide sprites
wide_shapes:	ds.l	PLAYER_FRAMES
wide_seed:	dc.w	0
fallen_near:	dc.w	0				; quarters of a line
fallen_far:	dc.w	0
blown_wide:	dc.w	0
WIDE_COLUMNS	equ	64
wide_columns:						; for the rows: 0 to WIDE_ROUND-1
COLUMN	set	177
	rept	WIDE_COLUMNS
	dc.w	COLUMN
COLUMN	set	(COLUMN*85+139)//WIDE_ROUND
	endr
