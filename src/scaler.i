; scaler.i - sizes and structures shared by every module

SCREEN_W	equ	320
SCREEN_H	equ	256
PLANES		equ	4
SCREEN_WORDS	equ	SCREEN_W/16
; One spare word at the left of every row. An image hanging off the left edge starts its blit there, so
; that the bits shifted into the first visible word are the right ones
GUARD_WORDS	equ	1
PLANE_ROW	equ	(SCREEN_WORDS+GUARD_WORDS)*2		; bytes from one plane's row to the next plane's
SCREEN_ROW	equ	PLANE_ROW*PLANES			; bytes from one line to the next
SCREEN_SIZE	equ	SCREEN_ROW*SCREEN_H

; one size of one image; made by tools/make_ladder.py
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
ob_z		rs.w	1	; distance, Z_NEAR to Z_FAR-1
ob_ladder	rs.l	1	; its image
OBJECT		rs.b	0

; a rectangle to clear before the buffer is used again
	rsreset
cl_dest		rs.l	1
cl_mod		rs.w	1
cl_size		rs.w	1	; BLTSIZE; 0 ends the list
CLEAR_ENTRY	rs.b	0
