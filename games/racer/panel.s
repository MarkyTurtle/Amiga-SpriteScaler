; panel.s - what the player reads, in hardware sprites: score, time and speed in a race, the name of the game and the best scores before one
;
; The game has a panel of its own, so engine.s includes this in place of hud.s (OWN_HUD). There are six sprites, and the bike needs them all. But a sprite can be used
; again further down, so each has five lives:
;
;	lines 2-9	SCORE		SPLIT		in the letters of the table of scores: three sprites each,
;	lines 11-18	score		split		and the same again
;	lines 20-37		time			in the middle a pair for the large digits, and small letters in the pair on the left
;	lines 37-231	the bike, with rain or snow above it; or before a race the logo, and what is under it
;	lines 234-255	speed	km/h	stage
;
; A pair of sprites shares three colours, and the copper changes them on the way down: that is where the metal of the digits comes from. For the panel at the top there is room for it
; in the copper list (panel_top.i). Further down the list belongs to the road. There, on every line from PANEL_LINE on, the move that sets colour 9 has nothing to do,
; as that colour does not change so near (floor.s leaves those alone). It is the last move of a line. So the first of them starts a piece of
; copper list elsewhere, that hands the sprites over and jumps back; the second does the same for their colours; and each of the others changes one colour.
; The first jumps to COP2LC and the second to COP1LC. The list puts both back at its end, before the next frame needs them.
;
; The score is the distance, SCORE_PASS for each bike passed, and what the checkpoints give.
;
; Only what has changed is drawn, and one thing at each update.
; The pictures and colours are made by make_panel.py.

HUD_TOP_END	equ	2+9+9+18				; at the most 38: the copper needs the next two lines, and then the road begins
MIDDLE_PANEL	equ	title_sprites		; what player.s shows if there is no player
MIDDLE_SIZE	equ	TITLE_SIZE
top_y		equ	2+$2c
second_y	equ	top_y+2*(8+1)
DASH_LINE	equ	PANEL_LINE+2		; where the lower one starts
dash_y		equ	DASH_LINE+$2c
DASH_ENTRY	equ	(PANEL_LINE-FLOOR_FIRST)*FLOOR_COPPER	; the first line without colour 9, from the start of the floor's lines
SCORE_PASS	equ	1000				; for each bike passed; and lost to one that comes past
SCORE_FINISH	equ	10000
SCORE_LEFT	equ	2				; for each fiftieth left at a checkpoint: 100 a second
SPLIT_SHOWN	equ	120				; how long the time for a stage stays after its end
HURRY		equ	10*50				; from here on the time flashes

; one sprite at the top, and the same sprite at the bottom
	rsreset
sp_top		rs.l	1+8			; two rows of text,
sp_below	rs.l	1+8
sp_second	rs.l	1+TIMER_LINES		; and the time, or small letters
sp_end		rs.l	1
SPRITE_SIZE	rs.b	0
	rsreset
da_first	rs.l	1+8			; the bar, or a word,
da_second	rs.l	1+SPEED_LINES		; and digits
da_end		rs.l	1
DASH_SIZE	rs.b	0
	rsreset
ti_word1	rs.l	1+LOGO_1_LINES
ti_word2	rs.l	1+LOGO_2_LINES
ti_row1		rs.l	1+8
ti_row2		rs.l	1+8
; the same memory with rows of text in it, which take more
TABLE_ROWS	equ	7				; the table: a heading, the scores, and one below. Or the options,
TITLE_ROWS	equ	TABLE_ROWS+3			; and under those what the game has found out about the machine
TITLE_ROW	equ	4*(1+8)				; bytes a row in each sprite
TITLE_SIZE	equ	TITLE_ROWS*TITLE_ROW+4
LOGO_TIME	equ	10*50				; how long each is there
TABLE_TIME	equ	8*50

; what copper.s leaves room for after each list
	rsreset
pc_width	rs.l	2			; the first detour: narrow sprites again, and the picture fetched as at the top (fetch.s),
pc_sprites	rs.l	HUD_SPRITES*4+5+3	; and what they show,
pc_colours	rs.l	DASH_COLOURS+3		; the second
pc_timer	rs.l	1			; the timer's colours now
pc_title	rs.w	1			; not 0: the lines have the logo's colours
		rs.w	1
PANEL_COPPER	rs.b	0

; Changes d0-d7/a0-a3
init_hud:
	lea	hud_sprites,a0
	move.w	#(SPRITE_SIZE*HUD_SPRITES+4+DASH_SIZE*HUD_SPRITES)/4-1,d0
.clear:
	clr.l	(a0)+
	dbra	d0,.clear
	lea	hud_sprites,a2
	lea	sprite_x(pc),a1
	moveq	#HUD_SPRITES-1,d7
.sprite:
	move.l	a2,a3
	move.w	-2*HUD_SPRITES(a1),d0
	move.w	#top_y,d1
	moveq	#8,d2
	bsr	sprite_control
	lea	sp_below(a3),a2
	move.w	-2*HUD_SPRITES(a1),d0
	move.w	#top_y+8+1,d1
	moveq	#8,d2
	bsr	sprite_control
	lea	sp_second(a3),a2
	move.w	(a1),d0
	move.w	#second_y,d1
	moveq	#TIMER_LINES,d2
	bsr	sprite_control
	move.l	a3,a2
	move.w	#HUD_SPRITES-1,d5
	sub.w	d7,d5
	mulu	#DASH_SIZE,d5
	lea	dash_sprites,a3
	add.w	d5,a3
	move.l	a2,-(sp)
	move.l	a3,a2
	move.w	2*HUD_SPRITES(a1),d0
	move.w	#dash_y,d1
	moveq	#8,d2
	bsr	sprite_control
	lea	da_second(a3),a2
	move.w	4*HUD_SPRITES(a1),d0
	move.w	#dash_y+9,d1
	moveq	#SPEED_LINES,d2
	bsr	sprite_control
	move.l	(sp)+,a2
	addq.l	#2,a1
	lea	SPRITE_SIZE(a2),a2
	dbra	d7,.sprite
	bsr	panel_reset
	lea	text_stage(pc),a0		; what never changes
	lea	dash_sprites+4*DASH_SIZE+da_first+4,a1
	move.w	#DASH_SIZE,d4
	bsr	draw_text
	lea	text_kmh(pc),a0
	lea	dash_sprites+2*DASH_SIZE+da_second+4+5*4,a1
	move.w	#DASH_SIZE,d4
	bsr	draw_text
	bra	show_title

	dc.w	8,24,40,264,280,296		; top
sprite_x:
	dc.w	8,24,144,160,280,296		; and under that
	dc.w	128,144,160,176,280,296		; bottom: the bar and STAGE,
	dc.w	134,150,166,182,280,296		; speed, KMH, and which stage

; to the start of a race. Changes d0/a0
panel_reset:
	clr.l	bonus
	clr.l	split_from
	clr.w	split_time
	rts

; --- drawing

; one letter or digit into a pair of sprites, over what is there. in: a0 = picture, two words a line, a1 = first line of the first sprite, d4.w = bytes from there to the second,
; d0.w = pixels from the left, d1.l = mask, from the left, of what it covers, d2.w = lines. out: a0 after the picture. Changes d0-d3/d5-d6/a1-a2
draw_cell:
	cmp.w	#16,d0
	blt	.not_second
	lea	(a1,d4.w),a1
	sub.w	#16,d0
	bra	.one_sprite
.not_second:
	move.l	d1,d3
	lsr.l	d0,d3
	tst.w	d3
	bne	.both
.one_sprite:					; mostly it is in one of the two only
	swap	d1
	lsr.w	d0,d1
	not.w	d1
	subq.w	#1,d2
.word_line:
	rept	2
	move.w	(a0)+,d3
	lsr.w	d0,d3
	move.w	(a1),d5
	and.w	d1,d5
	or.w	d3,d5
	move.w	d5,(a1)+
	endr
	dbra	d2,.word_line
	rts
.both:
	lsr.l	d0,d1
	not.l	d1
	lea	(a1,d4.w),a2
	move.w	d1,d6				; d6 = what stays in the second sprite,
	swap	d1				; d1 = and in the first
	subq.w	#1,d2
.line:
	rept	2
	moveq	#0,d3
	move.w	(a0)+,d3
	swap	d3
	lsr.l	d0,d3
	move.w	(a2),d5
	and.w	d6,d5
	or.w	d3,d5
	move.w	d5,(a2)+
	swap	d3
	move.w	(a1),d5
	and.w	d1,d5
	or.w	d3,d5
	move.w	d5,(a1)+
	endr
	dbra	d2,.line
	rts

; six small letters. in: a0 = text, a1 and d4 as for draw_cell. Changes d0-d3/d5-d7/a0-a4
draw_text:
	lea	text_shown+8(pc),a4		; none of them is to be left out
	move.l	#'    ',(a4)
	move.w	#'  ',4(a4)
	bra	print_text
; the small letters at the top, under the score. in: a0 = text. Only what differs is drawn. Changes d0-d7/a0-a4
print_small:
	lea	text_shown(pc),a4
	lea	hud_sprites+sp_second+4,a1
	move.w	#SPRITE_SIZE,d4
print_text:
	moveq	#0,d7				; d7 = pixels from the left
	move.l	a1,a3
.letter:
	moveq	#0,d1
	move.b	(a0)+,d1
	cmp.b	(a4)+,d1
	beq	.same
	move.b	d1,-1(a4)
	sub.w	#' ',d1
	mulu	#SMALL_LINES-1,d1
	move.l	a0,-(sp)
	lea	small_letters,a0
	add.w	d1,a0
	lea	letter_now(pc),a1		; with its shadow: the line above, one to the right
	moveq	#0,d2
	moveq	#SMALL_LINES-1-1,d1
.shadow:
	move.b	(a0)+,d0
	move.b	d0,(a1)
	not.b	d0
	and.b	d2,d0
	move.b	d0,2(a1)
	move.b	(a1),d2
	lsr.b	#1,d2
	addq.l	#4,a1
	dbra	d1,.shadow
	move.b	d2,2(a1)
	lea	letter_now(pc),a0
	move.l	a3,a1
	move.w	d7,d0
	move.l	#$f8000000,d1
	moveq	#SMALL_LINES,d2
	bsr	draw_cell
	move.l	(sp)+,a0
.same:
	addq.w	#5,d7
	cmp.w	#30,d7
	bne	.letter
	rts

; the rows at the top. in: a0 = six letters, d0.w = 0: on the left, 1: on the right. print_word: the upper one. Only what differs is drawn. Changes d0-d5/a0-a3
print_word:
	lea	words_shown(pc),a1
	lea	hud_sprites+sp_top+4,a2
	bra	print_row
print_top:
	lea	top_shown(pc),a1
	lea	hud_sprites+sp_below+4,a2
print_row:
	tst.w	d0
	beq	.left
	addq.l	#6,a1
	lea	3*SPRITE_SIZE(a2),a2
.left:
	move.w	#SPRITE_SIZE,d4
	moveq	#6,d5
	bra	print_letters

; digits into text. in: a0 = the last of them + 1, d1.w = how many, d2.l = number, less than 655360. Changes d0-d2/a0
put_number:
	subq.w	#1,d1
.digit:
	divu	#10,d2
	swap	d2
	add.b	#'0',d2
	move.b	d2,-(a0)
	clr.w	d2
	swap	d2
	dbra	d1,.digit
	rts

; --- one part each time

; Changes d0-d7/a0-a5
show_panel:
	bsr	panel_copper
	tst.b	playing
	bne	.no_title
	bsr	title_pages
.no_title:
	move.w	ticks,d0
	sub.w	d0,split_wait
	bpl	.showing
	clr.w	split_wait
.showing:
	addq.b	#1,panel_turn
	btst	#0,panel_turn
	beq	show_speed			; that changes the most
	moveq	#6,d0
	and.b	panel_turn,d0
	add.w	d0,d0
	move.l	panel_parts(pc,d0.w),a0
	jmp	(a0)
panel_parts:	dc.l	show_time,show_score,show_split,show_places

show_time:
	lea	text_score(pc),a0
	tst.b	cheat
	beq	.limit
	lea	text_free(pc),a0
.limit:
	tst.b	names_shown
	beq	.no_fork
	lea	text_left(pc),a0
.no_fork:
	moveq	#0,d0
	bsr	print_word
	moveq	#11*16+11-256,d2		; two empty ones
	tst.b	playing
	beq	.known
	moveq	#10*16+10-256,d2		; no limit: two dashes
	tst.b	cheat
	bne	.known
	moveq	#0,d2
	move.w	time_left,d2
	add.w	#49,d2
	divu	#50,d2
	cmp.w	#99,d2
	ble	.two_digits
	moveq	#99,d2
.two_digits:
	ext.l	d2
	divu	#10,d2
	move.w	d2,d1
	lsl.w	#4,d1
	swap	d2
	or.w	d1,d2
.known:
	cmp.b	time_shown(pc),d2
	beq	.same
	move.b	d2,time_shown
	move.w	#SPRITE_SIZE,d4
	moveq	#$f,d1
	and.w	d2,d1
	move.w	d1,-(sp)
	lsr.b	#4,d2
	ext.w	d2
	lea	hud_sprites+2*SPRITE_SIZE+sp_second+4,a1
	bsr	.digit
	move.w	(sp)+,d2
	lea	hud_sprites+3*SPRITE_SIZE+sp_second+4,a1
.digit:
	lea	timer_digits,a0			; each has a sprite to itself
	mulu	#TIMER_LINES*4,d2
	add.w	d2,a0
	moveq	#TIMER_LINES-1,d0
.line:
	move.l	(a0)+,(a1)+
	dbra	d0,.line
.same:
	rts

; distance, bikes passed and time left at the checkpoints. Worked out from those each time, so it cannot go wrong
; out: score, and in d2.l
work_out_score:
	move.l	travelled,d2			; in tens, as fewer digits change then
	lsr.l	#8,d2
	mulu	#10,d2
	move.w	passed,d0
	muls	#SCORE_PASS,d0
	add.l	d0,d2
	add.l	bonus(pc),d2
	bpl	.some
	moveq	#0,d2
.some:
	move.l	d2,score
	rts

show_score:
	move.l	score(pc),d2			; before a race: the last one's
	tst.b	playing
	beq	.number
	bsr	work_out_score
	tst.b	names_shown
	bne	.name				; before a fork: where the road on this side goes
.number:
	lea	text_number+6(pc),a0
	moveq	#6,d1
	bsr	put_number
	moveq	#0,d0				; (a0 = the first)
	bra	print_top
.name:
	move.l	name_left,a0
	moveq	#0,d0
	bra	print_top

; how long this stage is taking; for a while after a checkpoint, how long the last one took. Before a race: the best score
show_split:
	lea	text_best(pc),a0
	tst.b	playing
	beq	.word
	lea	text_split(pc),a0
	tst.b	names_shown
	beq	.word
	lea	text_right(pc),a0
.word:
	moveq	#1,d0
	bsr	print_word
	tst.b	playing
	bne	.race
	move.l	scores+se_score,d2
	lea	text_number+6(pc),a0
	moveq	#6,d1
	bsr	put_number
	moveq	#1,d0
	bra	print_top
.name:
	move.l	name_right,a0
	moveq	#1,d0
	bra	print_top
.race:
	tst.b	names_shown
	bne	.name
	moveq	#0,d2
	move.w	split_time(pc),d2
	tst.w	split_wait
	bne	.known
	cmp.w	#PHASE_LATE,phase
	bgt	.known
	move.l	race_time,d2
	sub.l	split_from(pc),d2
.known:
	divu	#5,d2				; tenths
	ext.l	d2
	divu	#600,d2				; : minutes
	lea	text_split_time+1(pc),a0
	move.w	d2,d0
	add.b	#'0',d0
	move.b	d0,-1(a0)
	clr.w	d2
	swap	d2
	divu	#10,d2				; tenths : seconds
	lea	text_split_time+6(pc),a0
	swap	d2
	move.b	d2,d0
	add.b	#'0',d0
	move.b	d0,-1(a0)
	clr.w	d2
	swap	d2
	lea	text_split_time+4(pc),a0
	moveq	#2,d1
	bsr	put_number
	lea	text_split_time(pc),a0
	moveq	#1,d0
	bra	print_top

; a new stage. Otherwise updates per second, on average since they were last shown
show_places:
	move.w	stage,d0
	cmp.w	stage_shown(pc),d0
	beq	.same_stage
	move.w	d0,stage_shown
	bra	show_stage
.same_stage:
	move.w	shown_time,d0
	cmp.w	#25,d0
	blt	.not_now
	moveq	#50,d2
	mulu	shown_updates,d2
	divu	d0,d2
	and.l	#$ffff,d2
	clr.w	shown_time
	clr.w	shown_updates
	lea	text_fps+6(pc),a0
	moveq	#2,d1
	bsr	put_number
	lea	text_fps(pc),a0
	bra	print_small
.not_now:
	rts

show_speed:
	tst.b	playing
	beq	show_words
	moveq	#0,d0
	move.w	speed,d0
	cmp.w	speed_shown(pc),d0
	beq	.same
	move.w	d0,speed_shown

; the bar: the part of it that is lit has colour 1 or 3, the rest 2
	lsl.w	#4,d0
	add.w	#MAX_SPEED/2,d0
	divu	#MAX_SPEED,d0			; d0 = blocks of 16
	moveq	#-1,d4
	move.w	d0,d1
	subq.w	#8,d1
	bpl	.half
	moveq	#0,d1
.half:
	cmp.w	#8,d0
	ble	.not_all
	moveq	#8,d0
.not_all:
	lsl.w	#2,d0
	lsl.w	#2,d1
	moveq	#0,d2				; d2 = mask for the left half
	tst.w	d0
	beq	.none
	moveq	#32,d3
	sub.w	d0,d3
	move.l	d4,d2
	lsl.l	d3,d2
.none:
	moveq	#0,d3				; d3 = for the right half
	tst.w	d1
	beq	.none_2
	moveq	#32,d5
	sub.w	d1,d5
	move.l	d4,d3
	lsl.l	d5,d3
.none_2:
	lea	dash_sprites+da_first+4,a1
	lea	bar_shape(pc),a0
	move.l	#$00000eee,d6			; the last three of the left half are yellow
	bsr	.half_bar
	move.l	d3,d2
	lea	dash_sprites+2*DASH_SIZE+da_first+4,a1
	move.l	#$0000eeee,d6			; and four of the right half red
	bsr	.half_bar

	move.w	speed_shown(pc),d5
	mulu	#7,d5
	moveq	#0,d6				; not 0 once there is a digit
	moveq	#0,d7				; d7 = pixels from the left
	divu	#100,d5
	bsr	.digit
	clr.w	d5
	swap	d5
	divu	#10,d5
	bsr	.digit
	swap	d5
	moveq	#1,d6
.digit:
	moveq	#10+1,d0			; an empty one
	or.b	d5,d6
	beq	.leading
	move.w	d5,d0
.leading:
	lea	digits_shown(pc),a0
	add.w	d7,a0
	cmp.b	(a0),d0
	beq	.the_same
	move.b	d0,(a0)
	mulu	#SPEED_LINES*4,d0
	lea	speed_digits,a0
	add.w	d0,a0
	lea	dash_sprites+da_second+4,a1
	movem.l	d5-d6,-(sp)
	move.w	#DASH_SIZE,d4
	move.w	d7,d0
	move.l	#$ffc00000,d1
	moveq	#SPEED_LINES,d2
	bsr	draw_cell
	movem.l	(sp)+,d5-d6
.the_same:
	add.w	#10,d7
.same:
	rts

; in: a0 = shape, a long for each line, a1 = first line of the first sprite, d2.l = what is lit, d6.l = which of it is colour 3. Changes d0-d1/d4-d5/d7/a0-a2
.half_bar:
	lea	DASH_SIZE(a1),a2
	not.l	d2
	or.l	d2,d6				; colours 2 and 3
	not.l	d2
	moveq	#8-1,d7
.bar_line:
	move.l	(a0)+,d0
	move.l	d0,d1
	and.l	d2,d0
	and.l	d6,d1
	move.w	d0,(a2)+
	move.w	d1,(a2)+
	swap	d0
	swap	d1
	move.w	d0,(a1)+
	move.w	d1,(a1)+
	dbra	d7,.bar_line
	rts
; 16 blocks, higher and higher: three pixels and a gap
bar_shape:
	dc.l	$00000000,$00000000,$00000000,$0000000e,$00000eee,$00eeeeee,$eeeeeeee,$eeeeeeee
	dc.l	$000000ee,$0000eeee,$00eeeeee,$eeeeeeee,$eeeeeeee,$eeeeeeee,$eeeeeeee,$eeeeeeee

; --- the bike has reached a checkpoint, or the finish: d0.w = PHASE_FINISHED then. Before there is new time. Changes d0-d1
split_reached:
	moveq	#0,d1
	move.w	time_left,d1
	mulu	#SCORE_LEFT,d1
	tst.b	cheat				; (no limit, so none left)
	beq	.limit
	moveq	#0,d1
.limit:
	cmp.w	#PHASE_FINISHED,d0
	bne	.stage
	add.l	#SCORE_FINISH,d1
.stage:
	add.l	d1,bonus
	move.l	race_time,d0
	sub.l	split_from(pc),d0
	move.w	d0,split_time
	move.l	race_time,split_from
	move.w	#SPLIT_SHOWN,split_wait
	rts

; which stage. in: d0.w = 0 for the first. Changes d0-d7/a0-a4
show_stage:
	addq.w	#1,d0
	mulu	#SPEED_LINES*4,d0
	lea	speed_digits,a0
	add.w	d0,a0
	lea	dash_sprites+4*DASH_SIZE+da_second+4,a1
	move.w	#DASH_SIZE,d4
	moveq	#9,d0
	move.l	#$ffc00000,d1
	moveq	#SPEED_LINES,d2
	bra	draw_cell

; --- the title

; the logo and the table take turns. While one is changed for the other the sprites have to be off, on every copper list that may be shown. Changes d0-d7/a0-a4
title_pages:
	tst.b	map_wanted
	bne	.nothing_yet
	move.w	verdict_time,d0
	beq	.no_verdict
	sub.w	ticks,d0
	bpl	.verdict
	moveq	#0,d0
.verdict:
	move.w	d0,verdict_time
.no_verdict:
	move.w	title_hidden(pc),d0
	beq	.shown
	subq.w	#1,d0
	move.w	d0,title_hidden
	bne	.done
	not.b	title_page
	beq	.logo_now
	clr.w	main_row
.logo_now:
	clr.w	title_time
	bra	show_page
.shown:
	tst.w	entry_row
	bmi	.no_entry
	clr.w	title_time			; a name is being entered. That was the table already
.done:
	rts
.no_entry:
	tst.w	menu_row
	bmi	.no_menu
	clr.w	title_time			; the options are in the table's sprites
	move.w	ticks,d0
	add.w	d0,menu_time
	cmp.w	#MENU_TIME,menu_time
	blt	.menu_stays
	bsr	menu_close
	bra	.no_menu
.menu_stays:
	tst.b	title_page
	bne	.done
	bra	.change
.no_menu:
	tst.b	title_wanted
	beq	.by_turns
	sf	title_wanted
	tst.b	title_page
	bne	.change
.by_turns:
	move.w	ticks,d0
	add.w	title_time(pc),d0
	move.w	d0,title_time
	tst.b	save_wanted			; and it stays until it can say how that went
	bne	.done
	tst.w	verdict_time
	bne	.done
	tst.b	title_page
	beq	.logo
	add.w	#LOGO_TIME-TABLE_TIME,d0
.logo:
	cmp.w	#LOGO_TIME,d0
	blt	.done
.change:
	move.w	#4,title_hidden			; (one more than there are lists)
	rts

.nothing_yet:
	move.w	#1,title_hidden
	rts

; back to the title, with the table if there is a name to enter. Changes d0-d7/a0-a4
show_title:
	clr.w	title_hidden
	clr.w	title_time
	tst.w	entry_row
	spl	title_page

; build its sprites, in memory that is only needed in a crash. The race before it has just ended. Changes d0-d7/a0-a4
show_page:
	clr.l	wreck_now			; crash.s has to make its mask again
	move.l	#$01010101,d0			; nothing like it
	lea	title_shown(pc),a0
	moveq	#TITLE_ROWS*12/4-1,d1
.nothing:
	move.l	d0,(a0)+
	dbra	d1,.nothing
	lea	title_sprites,a0
	move.w	#TITLE_SIZE*HUD_SPRITES/4-1,d0
.clear:
	clr.l	(a0)+
	dbra	d0,.clear
	tst.b	title_page
	bne	.table
	move.l	#title_sprites+ti_row1+4,title_rows

	lea	title_sprites,a3
	lea	panel_logo,a4
	moveq	#0,d7
.sprite:
	move.l	a3,a2
	move.w	#LOGO_1_X,d0
	move.w	#TITLE_FIRST+$2c,d1
	moveq	#LOGO_1_LINES,d2
	bsr	.place
	move.l	a4,a0
	moveq	#LOGO_1_LINES-1,d0
	bsr	.word
	move.w	#LOGO_2_X,d0
	move.w	#LOGO_2+$2c,d1
	moveq	#LOGO_2_LINES,d2
	bsr	.place
	lea	LOGO_1_LINES*24(a4),a0
	moveq	#LOGO_2_LINES-1,d0
	bsr	.word
	move.w	#112,d0
	move.w	#TITLE_ROW_1+$2c,d1
	moveq	#8,d2
	bsr	.place
	lea	8*4(a2),a2
	move.w	#112,d0
	move.w	#TITLE_ROW_2+$2c,d1
	moveq	#8,d2
	bsr	.place
	lea	TITLE_SIZE(a3),a3
	addq.l	#2,a4
	addq.w	#1,d7
	cmp.w	#HUD_SPRITES,d7
	bne	.sprite
	rts
.table:
	move.l	#title_sprites+4,title_rows
	lea	title_sprites,a3
	moveq	#0,d7
.table_sprite:
	move.l	a3,a2
	lea	table_lines,a0			; where each row is
	moveq	#TITLE_ROWS-1,d6
.row:
	move.w	#112,d0
	move.w	(a0)+,d1
	moveq	#8,d2
	bsr	.place
	lea	8*4(a2),a2
	dbra	d6,.row
	lea	TITLE_SIZE(a3),a3
	addq.w	#1,d7
	cmp.w	#HUD_SPRITES,d7
	bne	.table_sprite
	rts
.place:
	move.w	d7,d3
	lsl.w	#4,d3
	add.w	d3,d0
	bsr	sprite_control
	addq.l	#2,a2
	rts
.word:
.line:
	move.w	(a0),(a2)+
	move.w	12(a0),(a2)+
	lea	24(a0),a0
	dbra	d0,.line
	rts

; the two rows under the logo. Changes d0-d7/a0-a3
show_words:
	tst.w	title_hidden
	bne	.nothing
	tst.b	title_page
	bne	show_scores
	lea	text_start(pc),a0
	moveq	#0,d0
	bsr	.choice
	moveq	#1,d0
	bsr	saving_text			; the options have been changed
	bne	title_print
	lea	text_options(pc),a0
.choice:					; the one that is chosen has a dash at each side
	moveq	#' ',d1
	cmp.w	main_row,d0
	bne	.other
	moveq	#'-',d1
.other:
	move.b	d1,(a0)
	move.b	d1,11(a0)
	bra	title_print
.nothing:
	rts

; how the last race ended, or before the first what this runs on. out: a0 = text. Changes d0-d2
result_text:
	lea	text_machine,a0		
	move.w	result,d0
	beq	.row
	lea	text_reached(pc),a0
	cmp.w	#PHASE_FINISHED,d0
	bge	.finished
	move.w	result_stage,d0
	add.b	#'1',d0
	move.b	d0,9(a0)
	bra	.row
.finished:
	move.l	result_time,d2
	divu	#50,d2
	ext.l	d2
	divu	#60,d2				; seconds : minutes
	lea	text_finished(pc),a0
	move.w	d2,d0
	add.b	#'0',d0
	move.b	d0,7(a0)
	clr.w	d2
	swap	d2
	lea	11(a0),a0
	moveq	#2,d1
	bsr	put_number
	lea	text_finished(pc),a0
.row:
	rts

; twelve letters. in: a0 = text, d0.w = row. Changes d0-d5/a0-a3
title_print:
	lea	title_shown(pc),a1
	move.l	title_rows(pc),a2
	mulu	#12,d0
	add.w	d0,a1
	add.w	d0,a2				; (TITLE_ROW is three times that)
	add.w	d0,a2
	add.w	d0,a2
	move.w	#TITLE_SIZE,d4
	moveq	#12,d5
; the larger font, with a dark edge. in: a0 = text, a1 = what is there now, a2 = first line of the first sprite, two letters in each, d4.w = bytes from one to the next, d5.w = how many letters.
; Changes d0-d3/a0-a3
print_letters:
	moveq	#0,d1
.next:
	moveq	#0,d2
	move.b	(a0)+,d2
	cmp.b	(a1)+,d2
	beq	.same
	move.b	d2,-1(a1)
	move.w	d1,d3
	lsr.w	#1,d3
	mulu	d4,d3
	lea	(a2,d3.w),a3
	btst	#0,d1
	beq	.left
	addq.l	#1,a3
.left:
	sub.w	#' ',d2
	lsl.w	#3,d2
	move.l	a0,-(sp)
	lea	font(pc),a0
	add.w	d2,a0
	movem.l	d0/d4-d5,-(sp)
	moveq	#0,d3				; d3 = what the line above covers, a pixel wider on both sides,
	bsr	.thick				; and d4 = this one. d2 = the line itself
	moveq	#7-1,d5
.line:
	move.b	d2,(a3)
	or.b	d4,d3				; the dark edge: all around it
	move.b	d2,-(sp)
	move.b	d4,-(sp)
	bsr	.thick
	or.b	d4,d3
	move.b	2(sp),d0
	not.b	d0
	and.b	d3,d0
	move.b	d0,2(a3)
	addq.l	#4,a3
	move.b	(sp)+,d3
	addq.l	#2,sp
	dbra	d5,.line
	move.b	d2,(a3)				; (the last line of the font is empty)
	move.b	d3,2(a3)
	movem.l	(sp)+,d0/d4-d5
	move.l	(sp)+,a0
.same:
	addq.w	#1,d1
	cmp.w	d5,d1
	bne	.next
	rts
; the next line of a letter, two pixels thick. Changes d0
.thick:
	move.b	(a0)+,d2
	move.b	d2,d0
	lsr.b	#1,d0
	or.b	d0,d2
	move.b	d2,d4
	add.b	d4,d4
	move.b	d2,d0
	lsr.b	#1,d0
	or.b	d0,d4
	or.b	d2,d4
	rts

; the table: one of its rows each time, and always the one where somebody is entering a name. Changes d0-d7/a0-a3
show_scores:
	tst.w	menu_row
	bpl	show_menu
	move.w	entry_row,d0
	bmi	.no_entry
	bsr	.score
.no_entry:
	move.w	table_turn(pc),d0
	addq.w	#1,d0
	cmp.w	#TABLE_ROWS-1,d0
	blt	.turn
	moveq	#-1,d0
.turn:
	move.w	d0,table_turn
	bmi	.heading
	cmp.w	#SCORE_ROWS,d0
	beq	.below
.score:						; d0 = which
	move.w	d0,d4
	lea	text_row(pc),a1
	add.b	#'1',d0
	move.b	d0,(a1)
	move.w	d4,d1
	lsl.w	#3,d1				; (SCORE_ENTRY)
	lea	scores,a0
	add.w	d1,a0
	move.b	(a0),2(a1)
	move.b	1(a0),3(a1)
	move.b	2(a0),4(a1)
	move.l	se_score(a0),d2
	cmp.w	entry_row,d4		; the letter that is being chosen blinks
	bne	.no_blink
	btst	#3,vblank_count+1
	beq	.no_blink
	move.w	entry_letter,d1
	move.b	#'-',2(a1,d1.w)
.no_blink:
	lea	12(a1),a0
	moveq	#6,d1
	bsr	put_number
	lea	text_row(pc),a0
	move.w	d4,d0
	addq.w	#1,d0
	bra	title_print
.heading:
	lea	text_scores,a0
	tst.w	entry_row
	bmi	.high_scores
	lea	text_enter(pc),a0
.high_scores:
	moveq	#0,d0
	bra	title_print
.below:
	lea	text_well_done(pc),a0
	move.w	entry_row,d0
	beq	.record
	bpl	.print_below
	bsr	saving_text
	bne	.print_below
	bra	.press
.record:
	lea	text_record(pc),a0
	bra	.print_below
.press:
	bsr	result_text
	btst	#6,vblank_count+1
	bne	.print_below
	lea	text_press(pc),a0
.print_below:
	moveq	#TABLE_ROWS-1,d0
	bra	title_print

; how is it going with the disk? out: Z not set: a0 = what to say about it
saving_text:
	lea	text_saving(pc),a0
	tst.b	save_wanted
	bne.s	.say
	tst.w	verdict_time
	beq.s	.say
	lea	text_saved(pc),a0
	tst.b	verdict
	bpl.s	.saved
	lea	text_not_saved(pc),a0
.saved:
	moveq	#1,d1
.say:
	rts

; a race is over. Changes d0-d2/a0-a1
keep_score:
	bsr	work_out_score
	tst.b	cheat
	bne	.not_better
	bra	scores_add
.not_better:
	rts

; --- the copper

; after the last line of a list: put the two pointers back. Then, after its end, the detours. a1 = list, a2 = where to build. Changes d0-d2/a0/a2
build_panel_copper:
	move.l	a1,d1
	add.l	#COPPER_PANEL,d1		; the detours go there
	move.l	d1,d0
	POINTER	ch_detours-copper_head
	move.l	d1,d0
	add.l	#pc_colours,d0
	POINTER	ch_detours+8-copper_head

	lea	COPPER_PANEL(a1),a2
	move.w	#BPL1MOD,(a2)+			; from the end of this line to the start of the next
	move.w	screen_mod,(a2)+
	move.l	#BPLCON4<<16|$0011,(a2)+
	lea	dash_sprites,a0
	move.w	#SPR0PTH,d1
	moveq	#HUD_SPRITES-1,d2
.sprite:
	move.l	a0,d0
	addq.l	#4,d0
	move.w	d1,(a2)+
	swap	d0
	move.w	d0,(a2)+
	addq.w	#2,d1
	move.w	d1,(a2)+
	swap	d0
	move.w	d0,(a2)+
	addq.w	#2,d1
	move.w	d1,d0
	sub.w	#SPR0PTH+4,d0
	add.w	d0,d0
	add.w	#SPR0POS,d0
	move.w	d0,(a2)+
	clr.w	(a2)+				; shown when there is a race: panel_lines
	addq.w	#2,d0
	move.w	d0,(a2)+
	clr.w	(a2)+
	lea	DASH_SIZE(a0),a0
	dbra	d2,.sprite
	move.l	#$01fe0000,d0			; nothing, but on AGA machines
	moveq	#5-1,d2
.nothing:
	move.l	d0,(a2)+
	dbra	d2,.nothing
	tst.b	aga
	beq	.as_it_was
	lea	-5*4(a2),a2
	move.l	#(((PANEL_LINE+$2c)&255)<<24)|$ddfffe,(a2)+	; after this line has been fetched
	move.l	#DDFSTRT<<16|$30,(a2)+
	move.l	#DDFSTOP<<16|$d0,(a2)+
	move.w	#BPL1MOD,(a2)+
	move.w	screen_mod,(a2)+
	move.l	#FMODE<<16,(a2)+		; and its last pixels have been shown
.as_it_was:
	move.l	a1,d0
	add.l	#copper_head_end-copper_head+DASH_ENTRY+FLOOR_COPPER,d0
	bsr	.back
	lea	dash_colours,a0
	moveq	#DASH_COLOURS-1,d2
.colour:
	move.l	(a0)+,(a2)+
	dbra	d2,.colour
	add.l	#FLOOR_COPPER,d0
	bsr	.back
	clr.l	(a2)+				; pc_timer
	clr.l	(a2)+				; pc_title: it has to be set up

	lea	copper_head_end-copper_head+DASH_ENTRY+fc_colour9(a1),a2
	move.l	#COPJMP2<<16,(a2)
	lea	FLOOR_COPPER(a2),a2
	move.l	#COPJMP1<<16,(a2)
	lea	dash_moves,a0
	moveq	#DASH_MOVES-1,d2
.move:
	lea	FLOOR_COPPER(a2),a2
	move.l	(a0)+,(a2)
	dbra	d2,.move
	rts
.back:						; go on at d0
	move.w	#COP2LCH,(a2)+
	swap	d0
	move.w	d0,(a2)+
	move.w	#COP2LCH+2,(a2)+
	swap	d0
	move.w	d0,(a2)+
	move.l	#COPJMP2<<16,(a2)+
	rts

; the back buffer's list: the timer's colours, if they should be others. Changes d0-d1/a0-a3
panel_copper:
	lea	timer_normal,a0
	cmp.w	#HURRY,time_left
	bge	.plenty
	cmp.w	#PHASE_RACE,phase
	bne	.plenty
	tst.b	cheat
	bne	.plenty
	btst	#4,time_left+1
	beq	.plenty
	lea	timer_late,a0
.plenty:
	move.l	back_copper,a1
	lea	COPPER_PANEL(a1),a2
	cmp.l	pc_timer(a2),a0
	beq	.same
	move.l	a0,pc_timer(a2)
	lea	timer_at,a3
	moveq	#TIMER_LINES-1,d1
.line:
	move.w	(a3)+,d0
	move.w	(a0)+,(a1,d0.w)
	dbra	d1,.line
.same:
	rts

; the lower panel if there is a race, and the logo's colours if there is none. After second_road_colour, whose move those are in, and which is not at work then. Changes d0-d2/a0-a2
TITLE_LINES	equ	copper_head_end-copper_head+(TITLE_FIRST-FLOOR_FIRST)*FLOOR_COPPER+fc_second
panel_lines:
	move.l	back_copper,a1
	lea	COPPER_PANEL(a1),a2
	lea	TITLE_LINES(a1),a0
	tst.b	playing
	beq	.title
	cmp.w	#1,pc_title(a2)
	beq	.done
	move.w	#1,pc_title(a2)
	move.w	#TITLE_COLOURS-1,d0
.line:
	move.w	#$1fe,(a0)			; which does nothing
	lea	FLOOR_COPPER(a0),a0
	dbra	d0,.line
	lea	dash_sprites,a0
	moveq	#HUD_SPRITES-1,d0
.sprite:
	move.w	(a0),pc_sprites+10(a2)
	move.w	2(a0),pc_sprites+14(a2)
	lea	16(a2),a2
	lea	DASH_SIZE(a0),a0
	dbra	d0,.sprite
.done:
	rts
.title:
	cmp.w	#2,pc_title(a2)
	beq	.ready
	move.w	#2,pc_title(a2)
	move.w	#TITLE_COLOURS/3-1,d0
.three:						; the three pairs of sprites take turns
	move.w	#COLOR00+17*2,(a0)
	move.w	#COLOR00+21*2,FLOOR_COPPER(a0)
	move.w	#COLOR00+25*2,2*FLOOR_COPPER(a0)
	lea	3*FLOOR_COPPER(a0),a0
	dbra	d0,.three
	moveq	#HUD_SPRITES-1,d0
.hide:
	clr.w	pc_sprites+10(a2)
	clr.w	pc_sprites+14(a2)
	lea	16(a2),a2
	dbra	d0,.hide
.ready:
	lea	logo_colours,a2
	tst.b	title_page
	beq	.logo
	lea	table_colours,a2
.logo:
	lea	TITLE_LINES+2(a1),a0
	moveq	#TITLE_COLOURS/4-1,d0
.colours:
	rept	4
	move.w	(a2)+,REPTN*FLOOR_COPPER(a0)
	endr
	lea	4*FLOOR_COPPER(a0),a0
	dbra	d0,.colours
	tst.b	title_page
	beq	.sweep
	move.w	entry_row,d0			; whoever is entering a name does it in bright letters. So is the option that can be changed
	bpl	.lit
	move.w	menu_row,d0
	bmi	.no_light
	subq.w	#1,d0				; (the options begin where the table has its heading)
.lit:
	add.w	d0,d0
	lea	table_lines+2,a2
	move.w	(a2,d0.w),d0
	sub.w	#TITLE_FIRST+$2c,d0
	mulu	#FLOOR_COPPER,d0
	lea	TITLE_LINES+2(a1),a0
	add.w	d0,a0
	move.w	#$fff,d1
	btst	#2,vblank_count+1
	beq	.bright
	move.w	#$f64,d1
.bright:
	moveq	#8-1,d0
.name:
	move.w	d1,(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d0,.name
	rts
.sweep:
	move.w	vblank_count,d0			; and now and then light runs down it
	and.w	#127,d0
	cmp.w	#LOGO_2-TITLE_FIRST+LOGO_2_LINES-6,d0
	bge	.no_light
	mulu	#FLOOR_COPPER,d0
	lea	TITLE_LINES+2(a1),a0
	add.w	d0,a0
	moveq	#6-1,d0
.light:
	move.w	#$fff,(a0)
	lea	FLOOR_COPPER(a0),a0
	dbra	d0,.light
.no_light:
	rts

; 16 to 31, as in the lists at first: the top row, the logo's edges, and what is under it
hud_colours:
	dc.w	0,$fc4,$112,$fff, 0,$fc4,$112,$fff, 0,$fc4,$112,$fff, 0,0,0,0

score:		dc.l	0
title_rows:	dc.l	0				; the first row's first line
title_time:	dc.w	0
title_hidden:	dc.w	0				; not 0: the title's sprites are off for so many updates
table_turn:	dc.w	-1
bonus:		dc.l	0
split_from:	dc.l	0				; race_time at the last checkpoint
split_time:	dc.w	0				; how long the stage before it took
split_wait:	dc.w	0				; for so long yet
speed_shown:	dc.w	-1
stage_shown:	dc.w	-1
time_shown:	dc.b	-1				; two digits
panel_turn:	dc.b	0
text_shown:	dcb.b	2*8,' '			; what the small letters say, and room for what never changes
top_shown:	dcb.b	2*6,' '			; and in the rows at the top
words_shown:	dcb.b	2*6,' '
title_shown:	ds.b	TITLE_ROWS*12
	even
letter_now:	ds.w	2*SMALL_LINES			; low bytes stay 0
digits_shown:	dcb.b	22,-1				; the three of the speed, 10 apart
text_free:	dc.b	'FREE  '
text_score:	dc.b	'SCORE '
text_left:	dc.b	'LEFT  '
text_right:	dc.b	' RIGHT'
text_split:	dc.b	' SPLIT'
text_stage:	dc.b	' STAGE'
text_kmh:	dc.b	'KMH   '
text_fps:	dc.b	'FPS 50'
text_number:	dc.b	'000000'
text_split_time: dc.b	'0:00.0'
text_none:	dc.b	'            '
text_press:	dc.b	' PRESS FIRE '
text_start:	dc.b	' START GAME '			; (the first and last are spaces: see show_words)
text_options:	dc.b	'  OPTIONS   '
title_page:	dc.b	0				; not 0: the table
text_scores:	dc.b	'HIGH SCORES '
text_enter:	dc.b	'ENTER A NAME'
text_well_done:	dc.b	' WELL DONE! '
text_record:	dc.b	'NEW RECORD! '
text_saving:	dc.b	'  SAVING... '
text_saved:	dc.b	'   SAVED    '
text_not_saved:	dc.b	' NOT SAVED! '
text_row:	dc.b	'1 AAA 000000'
text_best:	dc.b	'  BEST'
text_reached:	dc.b	'   STAGE    '
text_finished:	dc.b	'  TIME 0:00 '
	even
font:	include	"font.i"
	even
