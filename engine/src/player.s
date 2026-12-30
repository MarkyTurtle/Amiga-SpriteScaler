; player.s - the player's character, in hardware sprites
;
; Six sprites, in three attached pairs: 48 pixels wide, in 15 colours. Nothing is blitted, and nothing has to be cleared.
; The HUD uses the same sprites at the top of the screen. Below it, in the gap before the backdrop, the copper gives them
; the frame to show, a place to show it and other colours. So the player can be anywhere from line PLAYER_TOP down.
;
; When there is no player, the copper gives them the HUD's middle panel instead, for a title or a table.

; The screen line on which the copper does it. Not the first line after the panel: the sprites read their next control words
; there, and would take them from a pointer that had just been changed
PLAYER_LINE	equ	HUD_TOP_END+1
PLAYER_TOP	equ	PLAYER_LINE+3

; set by the game
player_image:	dc.w	-1			; frame number, or -1 for the middle panel
player_x:	dc.w	SCREEN_W/2		; where its anchor goes
player_y:	dc.w	SCREEN_H		; the line below its last. At least PLAYER_TOP + PLAYER_LINES
player_colours:	dc.l	player_palette		; colours 17 to 31. Another palette can be used at any time
player_frames:	dc.l	player_gfx		; and other frames, of the same width, in chip memory. Their anchors are those of the first ones,
player_shapes:	dc.l	player_shape		; and this says where each is and how many lines it has: see make_sprites.py

; set up the back copper list. Changes d0-d6/a0-a3
update_player:
	move.l	back_copper,a1
; the same for the list in a1
update_player_list:
	lea	ch_player-copper_head(a1),a2	; four moves for each sprite: pointer high, low, position, control
	move.w	player_image(pc),d0
	bpl	.player
	ifd	WIDE_SPRITES
	move.w	#0,ch_wide-copper_head+2(a1)
	move.w	#$0011,ch_wide-copper_head+6(a1)
	endc

	lea	MIDDLE_PANEL,a0
	moveq	#HUD_SPRITES-1,d2
.panel:
	move.l	(a0),d1
	ifd	OWN_HUD
	tst.w	title_hidden
	beq.s	.visible
	moveq	#0,d1
.visible:
	endc
	move.w	d1,14(a2)
	swap	d1
	move.w	d1,10(a2)
	move.l	a0,d1
	addq.l	#4,d1
	move.w	d1,6(a2)
	swap	d1
	move.w	d1,2(a2)
	lea	MIDDLE_SIZE(a0),a0
	lea	16(a2),a2
	dbra	d2,.panel
	lea	hud_colours+2(pc),a3
	bra	.colours

.player:
	ifd	WIDE_SPRITES
	tst.l	wide_area
	beq.s	.narrow
	cmp.l	#player_gfx,player_frames	; (other pictures are only there as narrow ones)
	bne.s	.narrow
	bsr	wide_player
	move.l	player_colours(pc),a3
	bra	.colours
.narrow:
	move.w	#0,ch_wide-copper_head+2(a1)
	move.w	#$0011,ch_wide-copper_head+6(a1)
	endc
	ifd	WEATHER
	tst.w	weather				; the game puts something above the player, in the same sprites
	beq.s	.nothing_above
	bsr	weather_player
	move.l	player_colours(pc),a3
	bra	.colours
.nothing_above:
	endc
	add.w	d0,d0
	lea	player_anchors,a0
	move.w	player_x(pc),d2
	sub.w	(a0,d0.w),d2
	add.w	d0,d0
	add.w	d0,d0
	move.l	player_shapes(pc),a0
	add.w	d0,a0
	move.l	(a0)+,d1
	add.l	player_frames(pc),d1		; d1 = its data
	add.w	#$80,d2				; d2 = left edge
	move.w	player_y(pc),d3
	add.w	#$2c,d3				; d3 = raster line after the last
	move.w	d3,d4
	sub.w	(a0)+,d4			; d4 = first raster line
	move.w	(a0),a0				; a0 = bytes of a sprite
	moveq	#0,d5				; d5 = control word, but for the low bit of the position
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
	lsl.w	#8,d4				; d4 = first line in the high byte
	moveq	#3-1,d6
.pair:
	move.w	d2,d0
	move.w	d5,d3
	lsr.w	#1,d0
	bcc.s	.even
	addq.w	#1,d3
.even:
	and.w	#$ff,d0
	or.w	d4,d0
	move.w	d0,10(a2)
	move.w	d0,16+10(a2)
	move.w	d3,14(a2)
	or.w	#$80,d3				; attached
	move.w	d3,16+14(a2)
	move.w	d1,6(a2)
	swap	d1
	move.w	d1,2(a2)
	swap	d1
	add.l	a0,d1
	move.w	d1,16+6(a2)
	swap	d1
	move.w	d1,16+2(a2)
	swap	d1
	add.l	a0,d1
	add.w	#16,d2
	lea	32(a2),a2
	dbra	d6,.pair
	move.l	player_colours(pc),a3

; the colours, if this list has others
.colours:
	cmp.l	COPPER_PALETTE(a1),a3
	beq.s	.done
	move.l	a3,COPPER_PALETTE(a1)
	lea	ch_player_colours-copper_head+2(a1),a2
	moveq	#SPRITE_COLOURS-1,d0
.colour:
	move.w	(a3)+,(a2)
	addq.l	#4,a2
	dbra	d0,.colour
.done:
	rts

; a sprite's two control words. in: d0.w = x, d1 = first raster line, d2 = lines, a2 = where to put them. Changes d0-d4
sprite_control:
	add.w	d1,d2
	add.w	#$80,d0
	moveq	#0,d3				; second word: end line, high bits, low bit of x
	move.b	d2,d3
	lsl.w	#8,d3
	btst	#8,d1
	beq.s	.start_low
	addq.w	#4,d3
.start_low:
	btst	#8,d2
	beq.s	.end_low
	addq.w	#2,d3
.end_low:
	lsr.w	#1,d0
	bcc.s	.even
	addq.w	#1,d3
.even:
	move.w	d1,d4
	lsl.w	#8,d4
	move.b	d0,d4
	move.w	d4,(a2)+
	move.w	d3,(a2)
	rts
