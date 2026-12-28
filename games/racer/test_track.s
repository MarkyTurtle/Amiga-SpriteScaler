; test_track.s - track.s on its own at $10000, for test_track.py
	org	$10000
	bra.w	track_reset			; +0
	bra.w	track_advance			; +4
	dc.l	bend,hill,track_starts,EASE,pan,next_place	; +8
	include	"track.s"
bend:	dc.w	0
hill:	dc.w	0
pan:	dc.w	0
next_place:	dc.w	0
