; engine.s - the part of a game that every game shares. A game's main.s includes this and nothing else from here
;
; The game provides:
;	OBJECTS		how many objects there are (an equ, before the include)
;	objects		that many OBJECT structures (src/engine.i), with OBJECT_LIST or by hand
;	game_floor	a long: road_floor or checker_floor
;	game_update	called once per update with d0.w = fiftieths of a second since the last one, a6 = CUSTOM.
;			Sets the camera variables below, and distance. May change any register but a6
; It has music on two channels if it sets MUSIC, before the include: see music.s.
; It can draw something behind the objects, with a colour that changes from line to line, if it sets SECOND_ROAD: then it provides
; draw_second_road (a1 = screen buffer, a4 = its clear list, to be moved on), second_road_colour, and for floor.s split_shown, fork_row, lanes_row, split_start and split_end
; (see the racer's fork.s).
; It shows a player by setting the variables at the top of player.s.
; It has a panel of its own in place of hud.s if it sets OWN_HUD and PANEL_LINE: then it provides panel.s, panel_top.i and panel_copper (see the racer's).
; The build provides player.i (engine/tools/make_sprites.py), tables.i (images, engine/tools/make_ladder.py) and floor.i (engine/tools/make_floor.py).
; Modules hold code and have no sections of their own, so that tests can include them singly.

	include	"hardware.i"
	include	"engine.i"
	include	"floor_copper.i"

; one object. \1 = x, \2 = height, \3 = depth order (0 to SPACES-1), \4 = image
	ifnd	SPACES
SPACES	equ	OBJECTS
	endc
OBJECT_AT	macro
	dc.w	\1,\2,Z_GONE+(Z_FAR-Z_GONE)*(\3)/SPACES
	dc.l	\4_ladder
	endm

	section	program,code
	include	"startup.s"

; in: a6 = CUSTOM. Never returns
run_game:
	bsr	init_objects
	bsr	init_hud
	bsr	display_on
	bra.s	.first

; every frame is on the screen for one fiftieth of a second, so that is how much further the game goes in each; and for as long
; again as there was nothing new to show
.frame:
	bsr	next_buffer
.first:
	move.w	vblanks_late,d0
	sub.w	d0,vblanks_late			; (one more may come in between)
	addq.w	#1,d0
	move.w	d0,elapsed
	add.w	d0,shown_time
	addq.w	#1,shown_updates

	bsr	game_update
	move.l	back_clear,a4
	bsr	start_clear			; goes on while the CPU does the rest
	bsr	update_player
	bsr	update_floor
	ifd	SECOND_ROAD
	bsr	second_road_colour
	endc
	ifd	OWN_HUD
	bsr	panel_lines
	endc
	bsr	move_objects
	bsr	sort_objects
	bsr	wait_for_clear
	ifd	WEATHER
	bsr	bike_copy
	endc
	move.w	#$8400,DMACON(a6)		; from here on the CPU mostly waits for the blitter: let it have the memory first
	move.l	back_buffer,a1
	move.l	back_clear,a4
	ifd	SECOND_ROAD
	bsr	draw_second_road
	endc
	bsr	draw_objects
	move.w	d0,images_drawn
	WAITBLIT
	move.w	#$0400,DMACON(a6)
	bsr	show_back_buffer

	bra	.frame

elapsed:	dc.w	0
shown_time:	dc.w	0			; fiftieths, and updates in them, since show_statistics last showed them
shown_updates:	dc.w	0
images_drawn:	dc.w	0

	ifnd	OWN_HUD
; for games that want it: updates per second, on average since they were last shown, and images drawn, in the top panel's third row. Changes d0-d4/a0-a3
show_statistics:
	addq.b	#1,statistics_turn
	and.b	#7,statistics_turn
	bne.s	.not_now
	lea	statistics(pc),a0
	moveq	#2,d0
	moveq	#0,d1
	bsr	hud_print
	move.w	shown_updates,d2
	mulu	#50,d2
	divu	shown_time,d2
	and.l	#$ffff,d2
	clr.w	shown_time
	clr.w	shown_updates
	moveq	#2,d0
	moveq	#4,d1
	moveq	#2,d3
	ifd	NO_IMAGE_COUNT
	bra	hud_number
	else
	bsr	hud_number
	moveq	#0,d2
	move.w	images_drawn,d2
	moveq	#2,d0
	moveq	#10,d1
	moveq	#2,d3
	bra	hud_number
	endc
.not_now:
	rts
statistics_turn: dc.b	0
	even
	ifd	NO_IMAGE_COUNT
statistics:	dc.b	'FPS ',0
	else
statistics:	dc.b	'FPS     N   ',0
	endc
	even
	endc

; what the game sets
overlays:	ds.b	OVERLAY*OVERLAYS		; drawn after the objects, the last on top
view:						; the VIEW structure in engine.i
camera_x:	dc.w	0			; sideways position
camera_z:	dc.w	0			; distance travelled; wraps
camera_height:	dc.w	CAMERA_HEIGHT
horizon:	dc.w	HORIZON
bend:		dc.w	0
hill:		dc.w	0
pan:		dc.w	0
centre_x:	dc.w	SCREEN_W/2		; screen column of what is straight ahead
distance:	dc.w	0			; travelled since the last update
view_far:	dc.w	Z_FAR			; objects further away than this are not drawn: fog, or something in the way
floor_view:	dc.l	view			; the VIEW for the floor and backdrop, if a game wants another for them

	include	"display.s"
	include	"copper.s"
	include	"backdrop.s"
	include	"floor.s"
	ifnd	NO_CHECKER				; a game without that floor says so
	include	"checker.s"
	endc
	ifd	WIDE_FETCH
	include	"fetch.s"			; (after all that has FETCH_HERE in it)
	endc
	include	"objects.s"
	include	"draw.s"
	include	"input.s"
	include	"disk.s"
	ifd	DISK_WRITES
	include	"disk_write.s"
	endc
	include	"unpack.s"
	ifd	MUSIC
	include	"music.s"
	endc
	ifd	OWN_HUD
	include	"panel.s"
	else
	include	"hud.s"
	endc
	include	"player.s"
	include	"cull.s"
	include	"cache.s"
	include	"compose.s"
	include	"rotate.s"

	section	tables,data
	include	"tables.i"
	include	"floor.i"
	include	"player.i"
	ifd	MUSIC
	include	"music.i"
	endc

	ifnd	EXTRA_CLEARS
EXTRA_CLEARS	equ	0				; how many more rectangles a game draws by itself
	endc
	section	lists,bss
clear_list_a:	ds.b	CLEAR_ENTRY*(OBJECTS+OVERLAYS+2+EXTRA_CLEARS)
clear_list_b:	ds.b	CLEAR_ENTRY*(OBJECTS+OVERLAYS+2+EXTRA_CLEARS)
clear_list_c:	ds.b	CLEAR_ENTRY*(OBJECTS+OVERLAYS+2+EXTRA_CLEARS)
draw_order:	ds.l	OBJECTS
object_starts:	ds.w	OBJECTS
bands_now:	ds.l	16

	section	copper,bss_c
; the sprites, and an empty one for the two that are not used
hud_sprites:	ds.b	SPRITE_SIZE*HUD_SPRITES+4
	ifd	OWN_HUD
dash_sprites:	ds.b	DASH_SIZE*HUD_SPRITES
	endc
copper_a:	ds.b	COPPER_SIZE
copper_b:	ds.b	COPPER_SIZE
copper_c:	ds.b	COPPER_SIZE

	section	images,data_c
	include	"tables_gfx.i"
	include	"floor_gfx.i"
	even
player_gfx:	incbin	"player.spr"
	even
	ifd	MUSIC
music_gfx:	incbin	"music.smp"
	even
	endc

; every frame starts with this copper list. It waits until the interrupt has chosen a screen, then goes on with that one's list
copper_first:
	dc.w	BPLCON0,$0200			; no planes until the pointers are loaded
	ifd	WIDE_SPRITES
	dc.w	FMODE,0,BPLCON4,$0011
	endc
	dc.w	COLOR00,$0000
copper_first_sprites:
	rept	8
	dc.w	SPR0PTH+REPTN*4,0,SPR0PTH+REPTN*4+2,0
	endr
copper_first_colours:
	rept	SPRITE_COLOURS
	dc.w	COLOR00+34+REPTN*2,0		; hud_colours
	endr
	dc.w	(SWITCH_LINE<<8)|1,$fffe
	ifd	MUSIC
copper_music:
	dc.w	DMACON,$8200			; sound channels to turn on
	endc
	dc.w	COPJMP2,0
	dc.w	$ffff,$fffe

	section	screens,bss_c
screen_a:	ds.b	SCREEN_SIZE
screen_b:	ds.b	SCREEN_SIZE
screen_c:	ds.b	SCREEN_SIZE

	section	program,code
