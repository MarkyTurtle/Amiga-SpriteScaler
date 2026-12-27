; copper.s - building the two copper lists, one for each screen buffer
;
; Top:        3 planes, the front playfield only.
; Below that: from FLOOR_FIRST, dual playfield. Planes 1, 3, 5 are the front (objects); planes 2 and 4 are the floor.
; Fetching the floor's planes only where there can be floor leaves the blitter more time.

FLOOR_TOP	equ	FLOOR_FIRST+$2c		; raster line
SCREEN_MOD	equ	SCREEN_ROW-FETCH_BYTES
COPPER_PALETTE	equ	copper_head_end-copper_head+FLOOR_STATE_END	; the colours last given to the player: see player.s
COPPER_SIZE	equ	COPPER_PALETTE+4

; put a pointer into two copper moves. \1 = offset in the list; d0 = pointer, a1 = list. Changes d0
POINTER	macro
	move.w	d0,\1+6(a1)
	swap	d0
	move.w	d0,\1+2(a1)
	endm

; in: d2 = screen buffer, a1 = where to build. Changes d0-d2/a0/a2
build_copper:
	lea	copper_head(pc),a0
	move.l	a1,a2
	move.w	#(copper_head_end-copper_head)/2-1,d0
.copy:
	move.w	(a0)+,(a2)+
	dbra	d0,.copy

	move.l	d2,d0
	POINTER	ch_sky1-copper_head
	add.l	#PLANE_ROW,d2
	move.l	d2,d0
	POINTER	ch_sky2-copper_head
	move.l	d2,d0
	add.l	#SCREEN_ROW*FLOOR_FIRST,d0
	POINTER	ch_front2-copper_head
	add.l	#PLANE_ROW,d2
	move.l	d2,d0
	POINTER	ch_sky3-copper_head
	move.l	d2,d0
	add.l	#SCREEN_ROW*FLOOR_FIRST,d0
	POINTER	ch_front3-copper_head

	move.l	#hud_sprites,d2
	lea	ch_sprites-copper_head(a1),a0
	moveq	#8-1,d1
.sprite:
	move.l	d2,d0
	move.w	d0,6(a0)
	swap	d0
	move.w	d0,2(a0)
	addq.l	#8,a0
	cmp.w	#8-HUD_SPRITES,d1		; the last two share an empty one
	blt.s	.empty
	add.l	#SPRITE_SIZE,d2
.empty:
	dbra	d1,.sprite

	move.w	#(((FLOOR_TOP-1)&255)<<8)|$df,d1
	move.w	#FLOOR_LINES-1,d0
.line:
	move.w	d1,(a2)+			; the end of the line before. After line 255 this wraps, as it should
	move.w	#$fffe,(a2)+
	move.l	#BPLCON1<<16,(a2)+
	move.l	#BPL2MOD<<16,(a2)+
	move.l	#COLOR00<<16,(a2)+
	move.l	#(COLOR00+18)<<16,(a2)+
	move.l	#(COLOR00+20)<<16,(a2)+
	move.l	#(COLOR00+22)<<16,(a2)+
	add.w	#$100,d1
	dbra	d0,.line
	move.w	d1,(a2)+
	move.w	#$fffe,(a2)+
	move.l	#BPLCON0<<16|$0200,(a2)+
	move.l	#COLOR00<<16,(a2)+
	move.l	#$fffffffe,(a2)+
	move.w	#FLOOR_LINES,(a2)+		; COLOURS_WRONG: all of them
	moveq	#(FLOOR_STATE_END+4-SKY_LINES)/2-1,d0
.state:
	clr.w	(a2)+
	dbra	d0,.state
	rts

; point a copper list at the floor. in: a1 = list, d0 = from floor_update. Changes d0-d1/a0
set_floor_pointers:
	move.l	d0,d1
	POINTER	ch_floor1-copper_head
	move.l	d1,d0
	move.l	game_floor,a0
	add.l	fl_plane2(a0),d0
	POINTER	ch_floor2-copper_head
	rts

PTR	macro
	dc.w	\1,0,\1+2,0
	endm
BAND	macro
	dc.w	((\1+$2c)<<8)|1,$fffe,COLOR00,\2
	endm

copper_head:
	dc.w	BPLCON0,$0200			; no planes until the pointers are loaded
	dc.w	COLOR00,$0000
ch_sprites:
	rept	8
	dc.w	SPR0PTH+REPTN*4,0,SPR0PTH+REPTN*4+2,0
	endr
	dc.w	COLOR00+34,$fff,COLOR00+36,$000,COLOR00+38,$fff	; the HUD's colours, as in hud_colours
	dc.w	COLOR00+42,$fff,COLOR00+44,$000,COLOR00+46,$fff
	dc.w	COLOR00+50,$fff,COLOR00+52,$000,COLOR00+54,$fff
	dc.w	$1c01,$fffe			; the interrupt has switched lists by now
ch_sky1:	PTR	BPL1PTH
ch_sky2:	PTR	BPL2PTH
ch_sky3:	PTR	BPL3PTH
ch_front3:	PTR	BPL5PTH			; not in use until the horizon, so they can be loaded early
ch_floor2:	PTR	BPL4PTH
	dc.w	BPLCON1,0
	dc.w	BPL2MOD,SCREEN_MOD
	dc.w	BPLCON0,(PLANES<<12)|$0200
ch_top:
	BAND	0,$036
	BAND	14,$047
	BAND	28,$158
; the HUD's top panel is finished: give the sprites to the player
	dc.w	((PLAYER_LINE+$2c)<<8)|1,$fffe
ch_player:
	rept	HUD_SPRITES
	dc.w	SPR0PTH+REPTN*4,0,SPR0PTH+REPTN*4+2,0,SPR0POS+REPTN*8,0,SPR0POS+REPTN*8+2,0
	endr
ch_player_colours:
	rept	SPRITE_COLOURS
	dc.w	COLOR00+34+REPTN*2,0
	endr
	dc.w	((FLOOR_TOP-1)<<8)|$d9,$fffe	; as soon as the last sky line has been fetched
ch_floor1:	PTR	BPL2PTH
ch_front2:	PTR	BPL3PTH
	dc.w	BPLCON0,((PLANES+FLOOR_PLANES)<<12)|$0600	; dual playfield
copper_head_end:
