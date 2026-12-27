; test_music.s - music.s on its own at $10000, for test_music.py
	org	$10000
	bra.w	music_start			; +0
	bra.w	music_tick			; +4
	bra.w	music_stop			; +8
	dc.l	music_gfx,copper_music,music_volume			; +12
SWITCH_LINE	equ	$1c
	include	"hardware.i"
	include	"music.s"
copper_music:	dc.w	DMACON,$8200
	include	"music.i"
music_gfx:
