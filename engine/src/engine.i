; engine.i - sizes and structures shared by every module

; engine/tools/make_floor.py has the same numbers
	ifnd	HORIZON				; a game's game.cfg may say something else for these two
HORIZON		equ	100			; screen line. Always this on a road, to begin with on a checkerboard
	endc
MAX_HORIZON	equ	130			; the furthest a game may move it down
CAMERA_HEIGHT	equ	130			; lines from the horizon to the ground at Z_NEAR. The same goes for this
	ifnd	ROAD_HEIGHT
ROAD_HEIGHT	equ	90			; but a road's bitmap is drawn for this, and its camera is always there
	endc
LOWEST_HORIZON	equ	90			; a checkerboard's horizon may be from here to MAX_HORIZON
LOWEST_CHECKER	equ	128			; and it may be seen from this height up
FLOOR_FIRST	equ	41			; the first screen line of the back playfield: leaves an empty line above the backdrop
CLIMB_TOP	equ	HORIZON-30		; the first screen line that can have floor: the top of the steepest climb
BACKDROP_LINES	equ	48			; height of the backdrop, which ends at the horizon
BACKDROP_WRAP	equ	512			; it repeats after this many pixels
FLOOR_LINES	equ	SCREEN_H-FLOOR_FIRST
FLOOR_ROWS	equ	260-HORIZON		; rows in the road's bitmap
HILL_MIN	equ	-224
HILL_MAX	equ	608
HILL_STEP	equ	4			; hill_numbers says which map is the right one for every so many
FLOOR_ROW	equ	1024/8			; bytes in one plane's row of the floor bitmap
FAR_ODD		equ	FLOOR_ROW/2		; from a far row for even bands to the one for odd: these are stored half as wide
FAR_ASIDE	equ	66			; half the width of a far row's road, at the most
FAR_LEFT	equ	512-FAR_ASIDE-320-32	; columns at the left of the screen beyond which none of it can be seen. Further out there would be the row beside it
FAR_RIGHT	equ	512+FAR_ASIDE
FAR_SAFE	equ	12			; from this row on the road does not get so far, in any bend: make_floor.py checks
FLOOR_PLANES	equ	2
FAR_ROWS	equ	36			; rows whose colours are fading into the haze
SCREEN_W	equ	320
SCREEN_H	equ	256
PLANES		equ	3			; the front playfield
SCREEN_WORDS	equ	SCREEN_W/16
; One spare word at the left of every row. An image hanging off the left edge starts its blit there, so
; that the bits shifted into the first visible word are the right ones
GUARD_WORDS	equ	1
	ifd	WIDE_FETCH
ROW_LEFT	equ	4				; bytes before the picture, the guard with them. All rows start at a multiple of 4: fetch.s
	else
ROW_LEFT	equ	GUARD_WORDS*2
	endc
PLANE_ROW	equ	SCREEN_WORDS*2+ROW_LEFT			; bytes from one plane's row to the next plane's
SCREEN_ROW	equ	PLANE_ROW*PLANES			; bytes from one line to the next
SCREEN_SIZE	equ	SCREEN_ROW*SCREEN_H

; one size of one image; made by engine/tools/make_ladder.py
	rsreset
le_image	rs.l	1	; interleaved planes, chip memory
le_mask		rs.l	1	; the mask, repeated for each plane, or 0: the image fills its rectangle
le_words	rs.w	1	; width of a stored row in words
le_height	rs.w	1	; lines
le_hotx		rs.w	1	; the point placed at the object's position: middle of the base
le_hoty		rs.w	1
le_rowbytes	rs.w	1	; bytes from one line to the next, all planes
le_width	rs.w	1	; pixels
le_solid_x	rs.w	1	; largest fully opaque rectangle inside the image, for src/cull.s
le_solid_y	rs.w	1
le_solid_w	rs.w	1
le_solid_h	rs.w	1
le_closer	rs.w	1	; bytes of entries before this image's size 0: larger ones, for nearer than Z_NEAR
le_tiled	rs.w	1	; not 0: draw it in tiles, exactly as large as it should be. The scale it was made for, * 16384: draw_tiled
LADDER_ENTRY	rs.b	0

HUD_SPRITES	equ	6			; hardware sprites that are free: see hud.s and player.s
SPRITE_COLOURS	equ	15

; an object in the scene
	rsreset
ob_x		rs.w	1	; world position, 0 = straight ahead
ob_y		rs.w	1	; height of its base above the ground
ob_z		rs.w	1	; distance, Z_GONE to Z_FAR-1
ob_ladder	rs.l	1	; its image, or 0 to leave it out
OBJECT		rs.b	0

; an image drawn over the scene, at a place on the screen
	rsreset
ov_entry	rs.l	1	; LADDER_ENTRY, usually from a sheet of frames; 0 for none
ov_x		rs.w	1	; where its hot spot goes
ov_y		rs.w	1
OVERLAY		rs.b	0
OVERLAYS	equ	3

; Chip memory between the game and disk.s's buffer: only the boot block needs it. For what is made while the game runs, as it is full of rubbish at first. link.py keeps the game below it
ABOVE_GAME	equ	$7bf00
ABOVE_GAME_SIZE	equ	$900

; a rectangle to clear before the buffer is used again
	rsreset
cl_dest		rs.l	1
cl_mod		rs.w	1
cl_size		rs.w	1	; BLTSIZE; 0 ends the list
CLEAR_ENTRY	rs.b	0

; a floor
	rsreset
fl_gfx		rs.l	1	; bitmap, chip memory
fl_rows		rs.l	1	; for each row, its distance and its address in the bitmap
fl_colours	rs.l	1	; for each far row and one more for all the near ones. Road: colours 0, 9, 10, 11 in
				; even bands, then in odd bands; colour 9 may not differ in near rows. Checkerboard: colours 0
				; and 11 for each of 8 bands
fl_plane2	rs.l	1	; from the first plane to the second. 0: both use the same data
fl_left		rs.w	1	; bitmap column at the left of the screen, looking straight ahead from the middle
fl_wrap		rs.w	1	; mask for the camera's sideways position: -1, or the width of the repeating pattern - 1
fl_road		rs.w	1	; not 0: a road, with bends and hills but only one camera height. 0: a checkerboard,
				; seen from any height, but flat and straight

; what the camera sees: set by the game in the variable "view". The floor can have one of its own: see floor_view
	rsreset
vw_x		rs.w	1
vw_z		rs.w	1
vw_height	rs.w	1
vw_horizon	rs.w	1
vw_bend		rs.w	1	; the middle of the road is bend * z / 65536 pixels to the right at distance z
vw_hill		rs.w	1	; HILL_MIN (climbing) to HILL_MAX (over a brow): see floor.s
vw_pan		rs.w	1	; pixels the backdrop has moved to the left
VIEW		rs.b	0
