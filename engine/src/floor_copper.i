; floor_copper.i - the part of a copper list that floor.s, checker.s and backdrop.s look after: one of these a line

; put before an instruction with FETCH_BYTES in it, so that fetch.s can change that. \1 = 1 if it is added, -1 if it is taken away
	ifd	WIDE_FETCH
FETCHES	set	0
FETCH_HERE	macro
fetch_at_\<FETCHES>	equ	*			; (not a label, which would be the end of the local ones)
fetch_sign_\<FETCHES>	equ	\1
FETCHES	set	FETCHES+1
	endm
	else
FETCH_HERE	macro
	endm
	endc

; the copper instructions of one line
	rsreset
fc_wait		rs.l	1
fc_scroll	rs.l	1	; BPLCON1
fc_modulo	rs.l	1	; BPL2MOD: from the end of this line to the start of the next
fc_colour0	rs.l	1
fc_colour10	rs.l	1
fc_colour11	rs.l	1
	ifd	SECOND_ROAD
fc_second	rs.l	1			; a colour of the front playfield, or nothing
	endc
fc_colour9	rs.l	1			; the last: see PANEL_LINE in floor.s
FLOOR_COPPER	rs.b	0

FIRST_MODULO	equ	fc_modulo+2-FLOOR_COPPER

; after the end of a copper list, what is in it now
	ifd	OWN_HUD
	rsset	FLOOR_LINES*FLOOR_COPPER+32
	else
	rsset	FLOOR_LINES*FLOOR_COPPER+16
	endc
COLOURS_WRONG	rs.w	1			; road: lines, from the first, that may not have the colours of near rows
SKY_LINES	rs.w	1			; lines before the floor
BACKDROP_SHIFT	rs.w	1			; its BPLCON1
BACKDROP_AT	rs.w	1			; the backdrop's first line. 0: there is none yet
FLOOR_COLOURS	rs.l	1			; checkerboard: the colours it was last set up with (fl_colours)
BAND_LINES	rs.l	16			; checkerboard: first line and line after the last of each band, by band number
	ifd	SECOND_ROAD
SECOND_SHOWN	rs.w	1			; not 0: fc_second is in use
EDGE_LINES	rs.w	1			; how many lines have the game's own order of moves: the racer's tunnel.s
	endc
FLOOR_STATE_END	rs.b	0
