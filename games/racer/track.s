; track.s - the shape of the road, as data
;
; The bend, the hill and the way the car faces depend only on how far along the track the car is: not on its speed, on time, or on the frame rate.
; So the track is the same every time round, and the road stands still when the car does.
;
; test_track.py runs these two routines on an emulated 68000.

EASE_BITS	equ	11
EASE		equ	1<<EASE_BITS			; distance over which a section goes from the last one's shape to its own

	rsreset
ts_length	rs.w	1
ts_bend		rs.w	1
ts_hill		rs.w	1
SECTION		rs.b	0

; go to the start line. Changes a0
track_reset:
	move.l	#track,at_section
	clr.w	along
	clr.w	last_bend
	clr.w	last_hill
	clr.w	bend
	clr.w	hill
	clr.w	pan
	clr.l	turned
	rts

; go further along, and set bend, hill and pan. in: d0.w = distance. Changes d0-d2/a0
; pan is the sum of the bend over every step of the way, / 32768: how far the car has turned, for the backdrop
track_advance:
	move.l	at_section,a0
	move.w	along,d1
	add.w	d0,d1
.next:
	cmp.w	ts_length(a0),d1
	bcs.s	.here
	sub.w	ts_length(a0),d1
	move.w	last_bend,d0			; the section's whole turn: last * EASE/2 + this * (length - EASE/2)
	muls	#EASE/2,d0
	add.l	d0,turned
	move.w	ts_length(a0),d0
	sub.w	#EASE/2,d0
	muls	ts_bend(a0),d0
	add.l	d0,turned
	move.w	ts_bend(a0),last_bend
	move.w	ts_hill(a0),last_hill
	lea	SECTION(a0),a0
	tst.w	ts_length(a0)
	bne.s	.next
	lea	track,a0				; another lap
	bra.s	.next
.here:
	move.l	a0,at_section
	move.w	d1,along
	cmp.w	#EASE,d1
	bcs.s	.part
	move.w	ts_bend(a0),bend
	move.w	ts_hill(a0),hill
	move.w	last_bend,d0
	muls	#EASE/2,d0
	sub.w	#EASE/2,d1
	muls	bend,d1
	add.l	d1,d0
	bra.s	.turn
.part:						; last + (this - last) * along / EASE
	move.w	ts_bend(a0),d0
	sub.w	last_bend,d0
	muls	d1,d0
	asr.l	#8,d0
	asr.l	#EASE_BITS-8,d0
	add.w	last_bend,d0
	move.w	d0,bend
	move.w	ts_hill(a0),d0
	sub.w	last_hill,d0
	muls	d1,d0
	asr.l	#8,d0
	asr.l	#EASE_BITS-8,d0
	add.w	last_hill,d0
	move.w	d0,hill
	move.w	bend,d0				; last * along + (bend now - last) * along / 2
	sub.w	last_bend,d0
	muls	d1,d0
	asr.l	#1,d0
	muls	last_bend,d1
	add.l	d1,d0
.turn:
	add.l	turned,d0
	add.l	d0,d0
	swap	d0
	move.w	d0,pan
	rts

at_section:	dc.l	track				; where the car is: the section,
along:		dc.w	0				; and how far into it
last_bend:	dc.w	0				; the shape of the section before
last_hill:	dc.w	0
turned:		dc.l	0				; the sum of the bend up to the start of the section

; one section. \1 = length, at least EASE and less than 32768
; \2 = bend: -4800 (left) to 4800 (right)
; \3 = hill: -208 (climbing) to 592 (over a brow)
ROAD	macro
	iflt	(\1)-EASE
	fail	"a section of the track is shorter than EASE"
	endc
	dc.w	\1,\2,\3
	endm

; the last section must be straight and flat, as the start is, or the first lap would differ from the others
track:
	ROAD	4096,0,0
	ROAD	4096,2400,0
	ROAD	4096,0,400
	ROAD	4096,-3200,-160
	ROAD	4096,-3200,500
	ROAD	4096,0,-200
	ROAD	4096,1600,-200
	ROAD	4096,4800,0
	ROAD	4096,0,300
	ROAD	4096,0,592
	ROAD	4096,-4800,-200
	ROAD	4096,2400,0
	ROAD	4096,0,-120
	ROAD	4096,3200,350
	ROAD	4096,-1600,-200
	ROAD	4096,0,0
	dc.w	0
