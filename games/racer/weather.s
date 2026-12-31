; weather.s - rain, snow and sand, in the hardware sprites that show the bike
;
; They have nothing to do between the panel at the top and the top of the bike. A sprite can be used again below the last line of its picture: its data goes on with
; the place of the next one. So each of the six has a chain of WEATHER_DROPS small pictures and then the bike. Two sprites together have the bike's fifteen colours,
; so there are three pictures side by side in each row. There is one set of chains for each screen buffer, at the end of the memory for
; the stage's set (make_stages.py leaves it free): that costs a machine with 512K nothing.
;
; What falls keeps its column all the way down. Rows are ROW_SPACE apart, and every one that leaves at the bottom is replaced at the top.
; Only the places are worked out each time; the pictures stay. The bike's is copied when it changes.
;
; Sand is blown across as well: every column moves to the left, and comes back at the right.
;
; Rain also makes the road wet: DRAG_WET.

WEATHER_NONE	equ	0				; in weather_kinds
WEATHER_SNOW	equ	2
WEATHER_RAIN	equ	4
WEATHER_SAND	equ	6				; while there is a storm: storm.s
WEATHER_DROPS	equ	9
DROP_LINES	equ	10
DROP		equ	4+DROP_LINES*4			; two words that say where, then the picture
ROW_SPACE	equ	15
CHAIN		equ	WEATHER_DROPS*DROP+4+(PLAYER_LINES+1)*4
CHAINS		equ	HUD_SPRITES*CHAIN		; for one buffer
WEATHER_TOP	equ	PLAYER_TOP+1
DRAG_WET	equ	11
weather_area	equ	set_area+SET_SIZE-WEATHER_SIZE
	ifgt	3*CHAINS-WEATHER_SIZE
	fail	"WEATHER_SIZE in make_stages.py is too small"
	endc

; what is it like here? Called once an update. Changes d0-d3/a0-a1
weather_update:
	moveq	#0,d0
	move.w	place,d1
	cmp.w	set_loaded,d1			; only while the set is there, as the chains are in its memory
	bne	.is
	tst.w	fade_step
	beq	.shown
	tst.b	fade_look
	beq	.is
.shown:
	add.w	d1,d1
	lea	weather_kinds(pc),a0
	move.w	(a0,d1.w),d0
	tst.b	rain_on				; (fog.s)
	beq	.no_rain
	moveq	#WEATHER_RAIN,d0
.no_rain:
	tst.b	storm_on
	beq	.no_storm
	moveq	#WEATHER_SAND,d0
.no_storm:
	tst.w	look_shown			; not in a tunnel
	beq	.is
	cmp.w	#WEATHER_SAND,d0
	beq	.is
	moveq	#0,d0
.is:
	cmp.w	weather(pc),d0
	beq	.same
	move.w	d0,weather
	beq	.same
	bsr	make_drops
	move.w	weather(pc),d0
	movem.l	d4-d7/a2-a5,-(sp)
	bsr	wide_drops
	movem.l	(sp)+,d4-d7/a2-a5
.same:
	move.w	#DRAG*256,drag_now
	cmp.w	#WEATHER_RAIN,weather
	bne	.dry
	move.w	#DRAG_WET*256,drag_now
.dry:
	move.w	weather(pc),d0
	beq	.done
	lea	fall_speeds(pc),a0
	move.w	(a0,d0.w),d0
	mulu	ticks,d0
	bsr	wide_fall
	add.w	fallen(pc),d0
	cmp.w	#ROW_SPACE*WEATHER_COLUMNS*4,d0	; round and round: a whole number of times through the table
	blt	.in_table
	sub.w	#ROW_SPACE*WEATHER_COLUMNS*4,d0
.in_table:
	move.w	d0,fallen
	cmp.w	#WEATHER_SAND,weather
	bne	.done
	move.w	gust,d0				; faster in a gust
	lsr.w	#7,d0
	addq.w	#7,d0
	mulu	ticks,d0
	bsr	wide_blow
	add.w	blown(pc),d0
	cmp.w	#BLOWN_WIDE,d0
	blt	.not_round
	sub.w	#BLOWN_WIDE,d0
.not_round:
	move.w	d0,blown
	bsr	dusty
.done:
	rts

; the pictures into the chains. in: d0.w = weather. Changes d0-d3/a0-a1
make_drops:
	lea	snow_picture(pc),a1
	cmp.w	#WEATHER_SNOW,d0
	beq	.snow
	lea	sand_picture(pc),a1
	cmp.w	#WEATHER_SAND,d0
	beq	.snow
	lea	rain_picture(pc),a1
.snow:
	moveq	#-1,d0
	move.l	d0,bikes_shown
	move.l	d0,bikes_shown+4
	move.l	d0,bikes_shown+8
	lea	weather_area,a0
	moveq	#3*3-1,d3
.pair:
	moveq	#0,d0
	bsr	.chain				; the first of a pair: colours 1 and 2 of 15,
	moveq	#4,d0
	bsr	.chain				; and 4 and 8
	dbra	d3,.pair
	rts
.chain:
	moveq	#WEATHER_DROPS-1,d2
.drop:
	clr.l	(a0)+
	moveq	#DROP_LINES-1,d1
.line:
	move.l	(a1,d0.w),(a0)+
	addq.l	#8,a1
	dbra	d1,.line
	lea	-DROP_LINES*8(a1),a1
	dbra	d2,.drop
	lea	4+(PLAYER_LINES+1)*4(a0),a0
	rts

; the bike, with that above it. Called by update_player. in: d0.w = the bike's image, a1 = copper list, a2 = its four moves for each sprite. Changes d0-d7/a0/a2-a5
weather_player:
	move.w	d0,d1
	lsl.w	#3,d1
	move.l	player_shapes,a0
	add.w	d1,a0
	move.l	(a0)+,d1
	add.l	player_frames,d1		; d1 = the bike's data,
	move.w	(a0),d7				; d7 = its lines
	lea	weather_area,a4			; a4 = this buffer's chains
	lea	bikes_shown(pc),a3
	cmp.l	#copper_a,a1
	beq	.buffer
	lea	CHAINS(a4),a4
	addq.l	#4,a3
	cmp.l	#copper_b,a1
	beq	.buffer
	lea	CHAINS(a4),a4
	addq.l	#4,a3
.buffer:
	cmp.l	(a3),d1
	beq	.same_bike
	move.l	d1,(a3)
	move.l	d1,bike_from
	lea	WEATHER_DROPS*DROP+4(a4),a5
	move.l	a5,bike_to
	moveq	#1,d4
	add.w	d7,d4
	ext.l	d4
	divu	#3,d4
	move.w	d4,bike_third
.same_bike:
	add.w	d0,d0				; where the bike is, as in update_player
	lea	player_anchors,a0
	move.w	player_x,d2
	sub.w	(a0,d0.w),d2
	add.w	#$80,d2				; d2 = its left edge
	move.w	player_y,d3
	add.w	#$2c,d3
	move.w	d3,d4
	sub.w	d7,d4				; d4 = its first raster line
	move.w	d4,a5
	moveq	#0,d5
	move.b	d3,d5
	lsl.w	#8,d5
	btst	#8,d4
	beq	.start_low
	addq.w	#4,d5
.start_low:
	btst	#8,d3
	beq	.end_low
	addq.w	#2,d5
.end_low:
	lsl.w	#8,d4
	lea	WEATHER_DROPS*DROP(a4),a0
	moveq	#3-1,d6
.pair:
	move.w	d2,d0
	move.w	d5,d3
	lsr.w	#1,d0
	bcc	.even
	addq.w	#1,d3
.even:
	and.w	#$ff,d0
	or.w	d4,d0
	move.w	d0,(a0)
	move.w	d3,2(a0)
	move.w	d0,CHAIN(a0)
	or.w	#$80,d3				; attached
	move.w	d3,CHAIN+2(a0)
	add.w	#16,d2
	lea	2*CHAIN(a0),a0
	dbra	d6,.pair

; how many rows are there room for? The last of a chain are used, so that the bike comes straight after them
	moveq	#0,d6
	move.w	fallen(pc),d6
	divu	#ROW_SPACE,d6
	move.l	d6,d7
	swap	d7				; d7 = lines from the top to the first row, d6 = how many rows have come and gone
	move.w	a5,d0
	sub.w	#WEATHER_TOP+$2c+DROP_LINES+1-ROW_SPACE,d0
	sub.w	d7,d0
	ext.l	d0
	bpl	.room
	moveq	#0,d0
.room:
	divu	#ROW_SPACE,d0
	cmp.w	#WEATHER_DROPS,d0
	ble	.rows
	moveq	#WEATHER_DROPS,d0
.rows:
	lea	WEATHER_DROPS*DROP(a4),a4
	move.w	d0,d1
	mulu	#DROP,d1
	sub.w	d1,a4				; a4 = the first that is used
	neg.w	d6				; each row moves down one, so what was first is now second
	muls	#3*2,d6
	and.w	#(WEATHER_COLUMNS-1)*2,d6	; d6 = where the first row's columns are
	move.w	d7,d5
	lsr.w	#2,d5				; d5 = how far it has gone to the left, for the slant
	cmp.w	#WEATHER_SAND,weather
	bne	.slant
	add.w	blown(pc),d5
.slant:
	lsr.w	#1,d5				; in steps of two pixels, which is what the first word of a place counts in
	add.w	#WEATHER_TOP+$2c,d7
	lsl.w	#8,d7				; d7 = its line, in the high byte
	move.l	a4,a0
	subq.w	#1,d0
	bmi	.no_rows
.row:
	lea	weather_columns(pc),a5
	add.w	d6,a5
	addq.w	#3*2,d6
	and.w	#(WEATHER_COLUMNS-1)*2,d6
	move.w	d7,d3
	add.w	#DROP_LINES<<8,d3		; d3 = second word: the line after it,
	move.w	d3,d2
	or.w	#$80,d2				; d2 = and attached
	rept	3
	move.w	(a5)+,d1
	sub.w	d5,d1
	cmp.w	#$25,d1
	bge.s	*+6
	add.w	#BLOWN_WIDE/2,d1
	add.w	d7,d1
	swap	d1
	move.w	d3,d1
	move.l	d1,REPTN*2*CHAIN(a0)
	move.w	d2,d1
	move.l	d1,(REPTN*2+1)*CHAIN(a0)
	endr
	add.w	#ROW_SPACE<<8,d7
	addq.w	#ROW_SPACE/8,d5
	lea	DROP(a0),a0
	dbra	d0,.row
.no_rows:

	moveq	#HUD_SPRITES-1,d2		; the copper starts each chain
.start:
	move.l	(a4),d1
	move.w	d1,14(a2)
	swap	d1
	move.w	d1,10(a2)
	move.l	a4,d1
	addq.l	#4,d1
	move.w	d1,6(a2)
	swap	d1
	move.w	d1,2(a2)
	lea	CHAIN(a4),a4
	lea	16(a2),a2
	dbra	d2,.start
	rts

; the bike's picture under the drops, if it is another one than in this buffer the last time. By the blitter, so it has to wait for the end of clearing: engine.s calls it then. The six sprites' data is one
; after another where it comes from, and a chain apart where it goes. A row of a blit cannot be longer than 64 words, so it is done in three parts. in: a6 = CUSTOM. Changes d0-d3/a0-a1
bike_copy:
	move.w	bike_third(pc),d0
	beq	.done
	clr.w	bike_third
	move.l	bike_from(pc),a0
	move.l	bike_to(pc),a1
	move.w	d0,d1
	add.w	d1,d1				; d1 = words in a row,
	move.w	#HUD_SPRITES<<6,d2
	or.w	d1,d2				; d2 = BLTSIZE,
	add.w	d1,d1				; d1 = bytes
	WAITBLIT
	move.l	#$09f00000,BLTCON0(a6)
	move.l	#-1,BLTAFWM(a6)
	move.w	d1,d0
	add.w	d0,d0
	move.w	d0,BLTAMOD(a6)			; the other two parts
	move.w	#CHAIN,d0
	sub.w	d1,d0
	move.w	d0,BLTDMOD(a6)
	moveq	#3-1,d3
.part:
	WAITBLIT
	move.l	a0,BLTAPTH(a6)
	move.l	a1,BLTDPTH(a6)
	move.w	d2,BLTSIZE(a6)
	add.w	d1,a0
	add.w	d1,a1
	dbra	d3,.part
.done:
	rts
bike_from:	dc.l	0
bike_to:	dc.l	0
bike_third:	dc.w	0				; a third of its lines, with the one that ends it. 0: it is there

; the bike and the rider a little nearer to the colour of the sand. Changes d0-d2/d7/a0-a1
dusty:
	move.l	player_colours,a0
	lea	dusty_colours(pc),a1
	cmp.l	a0,a1
	beq	.done
	move.l	a1,player_colours
	move.l	#$0eee0eee,d7
	moveq	#8-1,d0
.pair:
	move.l	#$0c960c96,d1
	MIDDLE_OF	(a0),d1
	MIDDLE_OF	(a0),d1
	addq.l	#4,a0
	move.l	d1,(a1)+
	dbra	d0,.pair
.done:
	rts
dusty_colours:	ds.w	16

weather_kinds:	dc.w	0,0,WEATHER_SNOW,0,0,0,0,0,WEATHER_SNOW,0,0,0,0,WEATHER_RAIN,WEATHER_RAIN,0,0,0,0,0,0,0,0,WEATHER_SNOW,0	; for each place. (In Japan it is blossom, and ash between the volcanoes)
fall_speeds:	dc.w	0,1,11,2				; lines a fiftieth. Not a whole number of rows, or it would seem to stand still
weather:	dc.w	0
fallen:		dc.w	0
BLOWN_WIDE	equ	356				; as weather_columns
blown:		dc.w	0				; how far to the left
drag_now:	dc.w	DRAG*256
bikes_shown:	dc.l	-1,-1,-1			; whose picture is in each buffer's chains
; each line: planes 1 and 2 for the first sprite of a pair, 3 and 4 for the second. Rain is colours 10 and 11, snow 7 and 11
DROPLET	macro						; \1 = faint, \2 = bright
	dc.w	\2,(\1)|(\2),0,(\1)|(\2)
	endm
FLAKE	macro
	dc.w	(\1)|(\2),(\1)|(\2),\2,\1
	endm
rain_picture:
	DROPLET	%0000001000000000,0
	DROPLET	%0000001000000000,0
	DROPLET	%0000001000000001,0
	DROPLET	%0000010000000001,%0000010000000000
	DROPLET	%0000010000000001,%0000010000000000
	DROPLET	%0100000000000010,%0000000000000010
	DROPLET	%0100000000000010,%0000000000000010
	DROPLET	%0100000000000000,0
	DROPLET	%1000000000000000,%1000000000000000
	DROPLET	%1000000000000000,%1000000000000000
snow_picture:
	FLAKE	0,%0000000000000000
	FLAKE	0,%0000000000110000
	FLAKE	0,%0000000000110000
	FLAKE	0,%0010000000000000
	FLAKE	%0010000000000000,%0000000000000000
	FLAKE	0,%0000000000000000
	FLAKE	0,%0000001000000000
	FLAKE	0,%0000000000000000
	FLAKE	0,%0000000000000110
	FLAKE	0,%0000000000000110
sand_picture:						; colours 11 and 10
	DROPLET	0,%0000000001100000
	DROPLET	%0000000111111110,%0000000000011110
	DROPLET	0,0
	DROPLET	%0111111000000000,%0000011000000000
	DROPLET	0,%0000000000000010
	DROPLET	%0000111111111111,%0000000011111111
	DROPLET	0,0
	DROPLET	0,%0010000000000000
	DROPLET	%1111111100000000,%0000111100000000
	DROPLET	%0000000000011111,0
WEATHER_COLUMNS	equ	64				; a power of 2
weather_columns:						; / 2. $70 is the first that can be seen. Some are to the right of the screen, as they go to the left
COLUMN	set	177
	rept	WEATHER_COLUMNS
	dc.w	($74+COLUMN)/2
COLUMN	set	(COLUMN*85+139)//356
	endr
COLUMN	set	177						; the first ones again, for a row that goes over the end
	rept	2
	dc.w	($74+COLUMN)/2
COLUMN	set	(COLUMN*85+139)//356
	endr
