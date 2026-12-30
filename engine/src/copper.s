; copper.s - building the copper lists: a short one that always comes first, and one for each screen buffer
;
; Top:        3 planes, the front playfield only.
; Below that: from FLOOR_FIRST, dual playfield. Planes 1, 3, 5 are the front (objects); planes 2 and 4 are the floor.
; Fetching the floor's planes only where there can be floor leaves the blitter more time.

FLOOR_TOP	equ	FLOOR_FIRST+$2c		; raster line
SCREEN_MOD	equ	SCREEN_ROW-FETCH_BYTES
COPPER_PALETTE	equ	copper_head_end-copper_head+FLOOR_STATE_END	; the colours last given to the player: see player.s
	ifd	OWN_HUD
COPPER_PANEL	equ	COPPER_PALETTE+4			; the game's part
COPPER_SIZE	equ	COPPER_PANEL+PANEL_COPPER
	else
COPPER_SIZE	equ	COPPER_PALETTE+4
	endc

; put a pointer into two copper moves. \1 = offset in the list; d0 = pointer, a1 = list. Changes d0
POINTER	macro
	move.w	d0,\1+6(a1)
	swap	d0
	move.w	d0,\1+2(a1)
	endm

; the HUD's sprites and their colours into the list that always comes first. Changes d0-d2/a0-a1
build_first_copper:
	move.l	#hud_sprites,d2
	lea	copper_first_sprites,a0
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
	lea	hud_colours+2(pc),a1
	lea	copper_first_colours+2,a0
	moveq	#SPRITE_COLOURS-1,d1
.colour:
	move.w	(a1)+,(a0)
	addq.l	#4,a0
	dbra	d1,.colour
	rts

; in: d2 = screen buffer, a1 = where to build. Changes d0-d2/a0/a2
build_copper:
	lea	copper_head(pc),a0
	move.l	a1,a2
	move.w	#(copper_head_end-copper_head)/2-1,d0
.copy:
	move.w	(a0)+,(a2)+
	dbra	d0,.copy

	ifd	WIDE_FETCH
	add.l	#2,d2				; (the word before the guard)
	endc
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

	move.w	#(((FLOOR_TOP-1)&255)<<8)|$df,d1
	move.w	#FLOOR_LINES-1,d0
.line:
	move.w	d1,(a2)+			; the end of the line before. After line 255 this wraps, as it should
	move.w	#$fffe,(a2)+
	move.l	#BPLCON1<<16,(a2)+
	move.l	#BPL2MOD<<16,(a2)+
	move.l	#COLOR00<<16,(a2)+
	move.l	#(COLOR00+20)<<16,(a2)+
	move.l	#(COLOR00+22)<<16,(a2)+
	ifd	SECOND_ROAD
	move.l	#$1fe<<16,(a2)+
	endc
	move.l	#(COLOR00+18)<<16,(a2)+
	add.w	#$100,d1
	dbra	d0,.line
	move.w	d1,(a2)+
	move.w	#$fffe,(a2)+
	move.l	#BPLCON0<<16|$0200,(a2)+
	move.l	#COLOR00<<16,(a2)+
	ifd	OWN_HUD				; the game's part has used both pointers
	move.l	a1,d1
	move.w	#COP2LCH+2,(a2)+
	move.w	d1,(a2)+
	swap	d1
	move.w	#COP2LCH,(a2)+
	move.w	d1,(a2)+
	move.l	#copper_first,d1
	move.w	#COP1LCH+2,(a2)+
	move.w	d1,(a2)+
	swap	d1
	move.w	#COP1LCH,(a2)+
	move.w	d1,(a2)+
	endc
	move.l	#$fffffffe,(a2)+
	move.w	#FLOOR_LINES,(a2)+		; COLOURS_WRONG: all of them
	moveq	#(FLOOR_STATE_END+4-SKY_LINES)/2-1,d0
.state:
	clr.w	(a2)+
	dbra	d0,.state
	ifd	OWN_HUD
	bra	build_panel_copper
	else
	rts
	endc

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

copper_head:
ch_sky1:	PTR	BPL1PTH
ch_sky2:	PTR	BPL2PTH
ch_sky3:	PTR	BPL3PTH
ch_front3:	PTR	BPL5PTH			; not in use until the horizon, so they can be loaded early
ch_floor2:	PTR	BPL4PTH
	dc.w	BPLCON1,0
ch_mod:	dc.w	BPL2MOD,SCREEN_MOD
	dc.w	BPLCON0,(PLANES<<12)|$0200
	ifd	OWN_HUD
	include	"panel_top.i"			; ch_band0 to 2, and the game's own colours
	else
	dc.w	((0+$2c)<<8)|1,$fffe
ch_band0:	dc.w	COLOR00,$036
	dc.w	((14+$2c)<<8)|1,$fffe
ch_band1:	dc.w	COLOR00,$047
	dc.w	((28+$2c)<<8)|1,$fffe
ch_band2:	dc.w	COLOR00,$158
	endc
	ifd	WIDE_FETCH
	dc.w	((PLAYER_LINE-1+$2c)<<8)|1,$fffe
ch_before:	dc.w	BPL1MOD,SCREEN_MOD,BPL2MOD,SCREEN_MOD	; to where the next line starts
	endc
; the HUD's top panel is finished: give the sprites to the player
	dc.w	((PLAYER_LINE+$2c)<<8)|1,$fffe
	ifd	WIDE_SPRITES
ch_wide:	dc.w	FMODE,0,BPLCON4,$0011		; narrow or wide, and where the even ones' colours are. Neither does anything on the older chips
	endc
	ifd	WIDE_FETCH
ch_fetch:	dc.w	DDFSTRT,$30,DDFSTOP,$d0,BPL1MOD,SCREEN_MOD,BPL2MOD,SCREEN_MOD
	endc
ch_player:
	rept	HUD_SPRITES
	dc.w	SPR0PTH+REPTN*4,0,SPR0PTH+REPTN*4+2,0,SPR0POS+REPTN*8,0,SPR0POS+REPTN*8+2,0
	endr
ch_player_colours:
	rept	SPRITE_COLOURS
	dc.w	COLOR00+34+REPTN*2,0
	endr
	ifd	OWN_HUD
ch_detours:	PTR	COP2LCH
	PTR	COP1LCH
	endc
	dc.w	((FLOOR_TOP-1)<<8)|$d9,$fffe	; as soon as the last sky line has been fetched
ch_floor1:	PTR	BPL2PTH
ch_front2:	PTR	BPL3PTH
	dc.w	BPLCON0,((PLANES+FLOOR_PLANES)<<12)|$0600	; dual playfield
copper_head_end:
