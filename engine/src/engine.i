; engine.i - sizes and structures shared by every module

HORIZON		equ	100			; screen line. engine/tools/make_floor.py has the same two numbers
CAMERA_HEIGHT	equ	130			; lines below the horizon of the ground at Z_NEAR
FLOOR_LINES	equ	SCREEN_H-HORIZON
FLOOR_ROW	equ	1024/8			; bytes in one plane's row of the floor bitmap
FLOOR_PLANES	equ	2
SCREEN_W	equ	320
SCREEN_H	equ	256
PLANES		equ	3			; the front playfield
SCREEN_WORDS	equ	SCREEN_W/16
; One spare word at the left of every row. An image hanging off the left edge starts its blit there, so
; that the bits shifted into the first visible word are the right ones
GUARD_WORDS	equ	1
PLANE_ROW	equ	(SCREEN_WORDS+GUARD_WORDS)*2		; bytes from one plane's row to the next plane's
SCREEN_ROW	equ	PLANE_ROW*PLANES			; bytes from one line to the next
SCREEN_SIZE	equ	SCREEN_ROW*SCREEN_H

; one size of one image; made by engine/tools/make_ladder.py
	rsreset
le_image	rs.l	1	; interleaved planes, chip memory
le_mask		rs.l	1	; the mask, repeated for each plane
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
		rs.w	2
LADDER_ENTRY	rs.b	0

; an object in the scene
	rsreset
ob_x		rs.w	1	; world position, 0 = straight ahead
ob_y		rs.w	1	; height of its base above the ground
ob_z		rs.w	1	; distance, Z_NEAR to Z_FAR-1
ob_ladder	rs.l	1	; its image
OBJECT		rs.b	0

; a rectangle to clear before the buffer is used again
	rsreset
cl_dest		rs.l	1
cl_mod		rs.w	1
cl_size		rs.w	1	; BLTSIZE; 0 ends the list
CLEAR_ENTRY	rs.b	0

; a floor
	rsreset
fl_gfx		rs.l	1	; bitmap, chip memory
fl_colours	rs.l	1	; colours 0, 9, 11 of each line: even bands, then odd
fl_fixed	rs.l	1	; colour 10 of each line
fl_left		rs.w	1	; bitmap column at the left of the screen, looking straight ahead from the middle
fl_wrap		rs.w	1	; mask for the camera's sideways position: -1, or the width of the repeating pattern - 1
fl_bends	rs.w	1	; not 0 if curves apply
