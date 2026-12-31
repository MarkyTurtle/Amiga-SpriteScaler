; track.s - the shape of the road, as data
;
; The bend, the hill and the way the car faces depend only on how far along the track the car is: not on its speed, on time, or on the frame rate.
; So the track is the same every time, and the road stands still when the car does.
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

; to the start line, but facing the same way as now. Only from where the road is straight and flat, or it would jump. Changes d0-d1/a0
track_restart:
	move.w	pan,d0
	move.w	d0,-(sp)
	bsr	track_reset
	move.w	(sp)+,d0
	move.w	d0,pan
	ext.l	d0
	moveq	#15,d1
	asl.l	d1,d0
	move.l	d0,turned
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
	move.w	next_place,d0			; the end of a stage
	add.w	d0,d0
	add.w	d0,d0
	lea	track_starts,a0
	move.l	(a0,d0.w),a0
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
	move.w	d1,d0				; the hill starts and ends slowly: t * t * (3 - 2 * t), where t = along / EASE. If not, the horizon would jump, as it goes with the root of the hill
	lsr.w	#EASE_BITS-8,d0
	move.w	d0,d2
	mulu	d0,d0				; t * t, 16 bits after the point
	lsr.l	#2,d0				; (14, to fit)
	add.w	d2,d2
	neg.w	d2
	add.w	#3*256,d2			; 3 - 2 * t, with 8
	mulu	d2,d0
	lsr.l	#7,d0				; 15
	move.w	ts_hill(a0),d2
	sub.w	last_hill,d2
	muls	d2,d0
	add.l	d0,d0
	swap	d0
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
; \2 = bend: -6400 (left) to 6400 (right). From 4800 on nobody gets round at full speed: slow down, or end up on the grass
; \3 = hill: -208 (climbing) to 592 (over a brow)
ROAD	macro
	iflt	(\1)-EASE
	fail	"a section of the track is shorter than EASE"
	endc
	dc.w	\1,\2,\3
ROAD_LENGTH	set	ROAD_LENGTH+\1
	endm
ROAD_LENGTH	set	0
; the end of a stage: \1 = name for its length
STAGE_END	macro
	dc.w	0
\1	equ	ROAD_LENGTH
ROAD_LENGTH	set	0
	endm

; the road, stage by stage. They come in any order: next_place says which is next. Each starts and ends
; straight and flat, for at least as long as nothing stands beside it. Those that can be before a fork (see fork.s) are so from where it can be seen
track:
; beach: along the sea, over a dune and a bridge, and then one S to learn on
	ROAD	5120,0,0
	ROAD	6400,1200,0
	ROAD	5120,0,300
	ROAD	6400,-2400,0
	ROAD	5120,2000,200
	ROAD	6656,0,0
BRIDGE_1_AT	equ	ROAD_LENGTH-128			; over the bay: flat from where it can be seen to its end
	ROAD	4608,1400,0
	ROAD	3712,-1000,0
BRIDGE_1_LENGTH	equ	ROAD_LENGTH-BRIDGE_1_AT-256
	ROAD	3840,0,400
	ROAD	4096,5400,0
	ROAD	4096,-5400,0
	ROAD	5120,0,0
	ROAD	5120,800,0
COAST_END	equ	ROAD_LENGTH-2048			; the sea turns away: coast.s
	ROAD	10240,0,0
	STAGE_END	STAGE_1
track_1:
; desert: long, fast sweepers over dunes, and a double bend after the longest straight
	ROAD	5120,0,0
	ROAD	7680,2400,0
	ROAD	5120,0,300
	ROAD	6400,-2800,-100
	ROAD	7168,0,0
	ROAD	4608,-6300,0
	ROAD	3584,6000,0
STORM_AT	equ	ROAD_LENGTH				; a sandstorm, over the next sections (storm.s)
	ROAD	3840,0,0
	ROAD	6400,3000,200
	ROAD	3840,-1600,0
	ROAD	6400,-2400,-120
	ROAD	5120,0,350
STORM_LENGTH	equ	ROAD_LENGTH-STORM_AT
	ROAD	5120,2800,0
	ROAD	10240,0,0
	STAGE_END	STAGE_2
track_2:
; snow: steep hills, and bends that start on them
	ROAD	5120,0,0
	ROAD	5120,2400,-200
	ROAD	5120,0,500
	ROAD	5120,-3200,300
	ROAD	3840,0,-200
	ROAD	5120,3600,-160
	ROAD	3840,-2400,0
	ROAD	5120,0,592
	ROAD	5120,3200,400
	ROAD	3840,0,-200
	ROAD	3072,0,560				; a hairpin just over the top
	ROAD	5120,6400,300
	ROAD	3840,-2000,0
	ROAD	6656,0,0				; and a tunnel: flat from where its mouth can be seen to beyond its end
TUNNEL_3_AT	equ	ROAD_LENGTH-128
	ROAD	3584,1500,0
	ROAD	5120,-1200,0
TUNNEL_3_LENGTH	equ	ROAD_LENGTH-TUNNEL_3_AT
	ROAD	5120,-3600,0
	ROAD	5120,1600,300
	ROAD	10240,0,0
	STAGE_END	STAGE_3
track_3:
; India: wide and quick, with one tight corner after another through the town in the middle
	ROAD	5120,0,0
	ROAD	5120,2600,0
	ROAD	5120,-2200,150
	ROAD	6400,0,-60
	ROAD	3584,5200,0
	ROAD	3072,-5200,0
	ROAD	3584,6200,0
	ROAD	3840,0,300
	ROAD	3584,-6000,0
	ROAD	5120,2600,-100
	ROAD	5120,-3200,350
	ROAD	6144,0,0
	ROAD	3840,4400,200
	ROAD	10240,0,0
	STAGE_END	STAGE_4
track_4:
; city: flat, with sharp corners one after another
	ROAD	5120,0,0
	ROAD	3840,4000,0
	ROAD	2560,0,0
	ROAD	3840,-4000,0
	ROAD	2560,0,200
	ROAD	5120,4400,0
	ROAD	2560,-3200,0
	ROAD	6656,0,0				; an underpass
TUNNEL_5_AT	equ	ROAD_LENGTH-128
	ROAD	3584,-2200,0
	ROAD	4096,2200,0
TUNNEL_5_LENGTH	equ	ROAD_LENGTH-TUNNEL_5_AT
	ROAD	5120,-4400,0
	ROAD	2560,3600,0
	ROAD	2560,-3600,0
	ROAD	3840,0,300
	ROAD	3072,-6400,0				; a chicane
	ROAD	3072,6400,0
	ROAD	3072,0,0
	ROAD	5120,4200,0
	ROAD	2560,0,0
	ROAD	3840,-4000,0
	ROAD	10240,0,0
	STAGE_END	STAGE_5
track_5:
; meadows: hills to jump over, most bends hidden behind them, and the sharpest of all
	ROAD	5120,0,0
	ROAD	3840,0,592
	ROAD	5120,4400,592
	ROAD	2560,0,-200
	ROAD	3840,-4400,-208
	ROAD	3840,0,592
	ROAD	5120,-6400,500
	ROAD	3840,6400,0
	ROAD	6656,0,0
	ROAD	4608,1400,0
	ROAD	3712,-1000,0
	ROAD	3840,0,592
	ROAD	5120,4800,500
	ROAD	2560,-3600,-200
	ROAD	3840,0,592
	ROAD	3584,-6400,400
	ROAD	3584,6400,300
	ROAD	3584,-6400,0
	ROAD	3840,0,-208
	ROAD	10240,0,0
	STAGE_END	STAGE_6
track_6:
; along the beach to the fair, a side road that few will see in time, and the run to the finish. The people are there as soon as they are loaded, and again after the fork
	ROAD	5120,0,0
	ROAD	5120,1400,0
	ROAD	5120,-1400,0
	ROAD	14080,0,0
	STAGE_END	STAGE_7
track_7:
; Rome: over its hills, always turning, with one lane closed for roadworks, and over the river
	ROAD	5120,0,0
	ROAD	5120,2600,-208
	ROAD	3840,-3000,-208
	ROAD	5120,0,592
	ROAD	3840,3400,450
	ROAD	3840,-3400,300
	ROAD	4096,2400,0
WORKS_AT	equ	ROAD_LENGTH+2300
	ROAD	8192,0,0
	ROAD	3584,-3200,-208
	ROAD	3584,3200,-208
	ROAD	3584,-6300,-208				; the pass: up round a hairpin, and over
	ROAD	3840,0,592
	ROAD	3840,3800,592
	ROAD	3584,-3800,400
	ROAD	3584,6000,200
	ROAD	3840,-2200,0
	ROAD	6656,0,0				; over the strait
BRIDGE_8_AT	equ	ROAD_LENGTH-128
	ROAD	6272,-900,0
BRIDGE_8_LENGTH	equ	ROAD_LENGTH-BRIDGE_8_AT-256
	ROAD	5120,0,300
	ROAD	3840,-2800,-100
	ROAD	10240,0,0
	STAGE_END	STAGE_8
track_8:
; Japan: flowing from one bend into the next, and over a bay
	ROAD	5120,0,0
	ROAD	6400,2200,0
	ROAD	5120,-2600,200
	ROAD	5120,0,0
	ROAD	3840,3800,-100
	ROAD	3840,-3800,0
	ROAD	4608,0,400
	ROAD	5120,4600,0
	ROAD	3840,-2400,0
	ROAD	6656,0,0
BRIDGE_9_AT	equ	ROAD_LENGTH-128
	ROAD	6272,1000,0
BRIDGE_9_LENGTH	equ	ROAD_LENGTH-BRIDGE_9_AT-256
	ROAD	5120,-3400,250
	ROAD	3840,3200,0
	ROAD	3584,-6000,0
	ROAD	5120,0,300
	ROAD	10240,0,0
	STAGE_END	STAGE_9
track_9:
; the Alps: up to the pass round one hairpin after another, through the mountain, and down again
	ROAD	5120,0,0
	ROAD	3840,2400,-208
	ROAD	3584,-6000,-208
	ROAD	3840,1200,-208
	ROAD	3584,6200,-208
	ROAD	3840,0,-208
	ROAD	3584,-6400,-160
	ROAD	4096,0,592
	ROAD	3840,3600,300
	ROAD	6656,0,0
TUNNEL_10_AT	equ	ROAD_LENGTH-128
	ROAD	3584,-1400,0
	ROAD	4096,1400,0
TUNNEL_10_LENGTH	equ	ROAD_LENGTH-TUNNEL_10_AT
	ROAD	5120,2800,0
	ROAD	3584,-6200,450
	ROAD	3584,6200,450
	ROAD	3840,0,-100
	ROAD	3840,-3600,500
	ROAD	5120,1800,300
	ROAD	10240,0,0
	STAGE_END	STAGE_10
track_10:
; Egypt: straight and fast past the temples, then between the dunes
	ROAD	5120,0,0
	ROAD	7680,-1800,0
	ROAD	6144,0,200
	ROAD	5120,3400,0
	ROAD	5120,0,0
	ROAD	4096,-6000,0
	ROAD	5120,2200,300
	ROAD	6144,0,-100
	ROAD	5120,-3600,200
	ROAD	3840,3600,0
	ROAD	4608,0,400
	ROAD	3840,6200,300
	ROAD	5120,-1500,0
	ROAD	10240,0,0
	STAGE_END	STAGE_11
track_11:
; Norway: along the fjord in the dark, and over it
	ROAD	5120,0,0
	ROAD	3840,3600,0
	ROAD	3840,-3600,-120
	ROAD	4608,0,400
	ROAD	3840,4400,200
	ROAD	3584,-6000,0
	ROAD	3840,2000,0
	ROAD	6656,0,0
BRIDGE_12_AT	equ	ROAD_LENGTH-128
	ROAD	6272,1200,0
BRIDGE_12_LENGTH	equ	ROAD_LENGTH-BRIDGE_12_AT-256
	ROAD	4096,-3000,250
	ROAD	3840,3800,0
	ROAD	3584,-6200,-150
	ROAD	3840,0,500
	ROAD	5120,2400,0
	ROAD	10240,0,0
	STAGE_END	STAGE_12
track_12:
; Petra: winding between the walls of the canyon, in long bends that follow each other
	ROAD	5120,0,0
	ROAD	5120,2400,0
	ROAD	5120,-2800,0
	ROAD	5120,3000,100
	ROAD	5120,-3200,0
	ROAD	5120,0,-100
	ROAD	4096,4200,0
	ROAD	4096,-4200,0
	ROAD	5120,2200,250
	ROAD	5120,0,0
	ROAD	3840,-5800,0
	ROAD	3840,3600,0
	ROAD	5120,-2000,-80
	ROAD	6144,1200,300
	ROAD	10240,0,0
	STAGE_END	STAGE_13
track_13:
; the jungle: hardly ever straight, and hardly ever level
	ROAD	5120,0,0
	ROAD	4096,3000,-100
	ROAD	4096,-3200,250
	ROAD	3840,4200,0
	ROAD	3840,-2400,-160
	ROAD	3840,0,480
	ROAD	3584,6100,200
	ROAD	4096,-3600,0
	ROAD	3840,2800,300
	ROAD	3584,-6200,0
	ROAD	3840,3600,-120
	ROAD	3840,0,500
	ROAD	4096,-2600,200
	ROAD	3840,4400,0
	ROAD	10240,0,0
	STAGE_END	STAGE_14
track_14:
; London: round one corner after another, and over the river
	ROAD	5120,0,0
	ROAD	3584,4400,0
	ROAD	2560,0,0
	ROAD	3584,-5000,0
	ROAD	3840,0,150
	ROAD	3584,6000,0
	ROAD	2560,-2400,0
	ROAD	6656,0,0
BRIDGE_15_AT	equ	ROAD_LENGTH-128
	ROAD	6272,-700,0
BRIDGE_15_LENGTH	equ	ROAD_LENGTH-BRIDGE_15_AT-256
	ROAD	3072,4600,0
	ROAD	2560,0,0
	ROAD	3584,-6200,0
	ROAD	3072,3400,0
	ROAD	3840,0,250
	ROAD	3584,4800,0
	ROAD	3584,-3600,0
	ROAD	10240,0,0
	STAGE_END	STAGE_15
track_15:
; autumn: over gentle hills on country roads
	ROAD	5120,0,0
	ROAD	6400,2000,150
	ROAD	5120,-2600,300
	ROAD	5120,0,-120
	ROAD	4608,3600,350
	ROAD	4096,-4600,0
	ROAD	5120,1500,400
	ROAD	3840,0,-150
	ROAD	3584,-6000,300
	ROAD	4096,3200,0
	ROAD	5120,-2000,350
	ROAD	5120,0,-80
	ROAD	3840,3800,250
	ROAD	10240,0,0
	STAGE_END	STAGE_16
track_16:
; Venice: over one bridge after another, between houses, always bending
	ROAD	5120,0,0
	ROAD	3840,4200,0
	ROAD	2560,-2600,0
	ROAD	3072,-5200,0
	ROAD	3840,0,592
	ROAD	3584,5600,300
	ROAD	2560,0,0
	ROAD	3584,-4600,-60
	ROAD	3840,3200,592
	ROAD	6656,0,0
BRIDGE_17_AT	equ	ROAD_LENGTH-128
	ROAD	6272,900,0
BRIDGE_17_LENGTH	equ	ROAD_LENGTH-BRIDGE_17_AT-256
	ROAD	3072,-5800,0
	ROAD	2560,0,0
	ROAD	3072,5800,0
	ROAD	3840,-2400,592
	ROAD	3584,4600,200
	ROAD	3072,-6000,0
	ROAD	3840,0,592
	ROAD	3584,5200,0
	ROAD	10240,0,0
	STAGE_END	STAGE_17
track_17:
; Monaco: up from the harbour, round the slowest bend of all, down again, and through the tunnel
	ROAD	5120,0,0
	ROAD	3840,4800,-208
	ROAD	5120,-1800,-208
	ROAD	3072,5600,0
	ROAD	3840,0,592
	ROAD	3072,-6400,300
	ROAD	2560,6400,200
	ROAD	3072,-4800,0
	ROAD	4608,0,0
TUNNEL_18_AT	equ	ROAD_LENGTH-128
	ROAD	5120,1800,0
	ROAD	3072,0,0
TUNNEL_18_LENGTH	equ	ROAD_LENGTH-TUNNEL_18_AT
	ROAD	4096,0,0
	ROAD	3584,-6200,0
	ROAD	2560,5800,0
	ROAD	3072,-3600,0
	ROAD	3840,5200,-100
	ROAD	3584,-5600,300
	ROAD	3072,6300,0
	ROAD	10240,0,0
	STAGE_END	STAGE_18
track_18:
; Hong Kong: up and down between the towers, with corners where one does not expect them
	ROAD	5120,0,0
	ROAD	3584,-4600,0
	ROAD	2560,0,-208
	ROAD	3072,5600,-208
	ROAD	3840,0,592
	ROAD	3584,-5800,592
	ROAD	3072,3400,0
	ROAD	5120,0,0
	ROAD	2560,6200,0
	ROAD	2560,-6200,0
	ROAD	3840,0,-208
	ROAD	3584,4800,592
	ROAD	5120,-1600,200
	ROAD	3072,-6000,0
	ROAD	3072,5200,-208
	ROAD	3840,0,592
	ROAD	3584,-5600,400
	ROAD	10240,0,0
	STAGE_END	STAGE_19
track_19:
; Greece: along the cliffs, round one bay after another, and over the hill to the next
	ROAD	5120,0,0
	ROAD	5120,-2800,0
	ROAD	3840,4200,300
	ROAD	3072,-5600,592
	ROAD	3840,0,-208
	ROAD	4096,4800,-208
	ROAD	3840,0,592
	ROAD	3584,-5200,500
	ROAD	3072,6000,0
	ROAD	5120,0,0
	ROAD	5120,2400,592
	ROAD	3584,-6200,200
	ROAD	3840,3000,-208
	ROAD	3840,0,592
	ROAD	3072,5600,300
	ROAD	3072,-5800,0
	ROAD	3840,1800,592
	ROAD	3584,-4600,200
	ROAD	10240,0,0
	STAGE_END	STAGE_20
track_20:
; Route 66: dead straight and very fast, and then all at once it is not
	ROAD	5120,0,0
	ROAD	10240,0,0
	ROAD	3584,-6000,0
	ROAD	3840,0,300
	ROAD	8192,1200,592
	ROAD	3072,6300,0
	ROAD	3072,-6300,0
	ROAD	10240,0,0
	ROAD	3584,5600,592
	ROAD	5120,-1400,-100
	ROAD	7680,0,0
	ROAD	3072,-6400,300
	ROAD	3584,4800,0
	ROAD	3840,0,592
	ROAD	3584,5800,0
	ROAD	10240,0,0
	STAGE_END	STAGE_21
track_21:
; the outback: long bends over low hills, that close up when one is used to them
	ROAD	5120,0,0
	ROAD	7680,2600,300
	ROAD	5120,0,-100
	ROAD	6400,-3200,400
	ROAD	3584,-6200,0
	ROAD	5120,0,592
	ROAD	7168,3400,0
	ROAD	3584,6300,0
	ROAD	3840,-2000,592
	ROAD	6400,-3600,200
	ROAD	3072,-6400,0
	ROAD	5120,0,500
	ROAD	5120,4400,0
	ROAD	3584,-5800,592
	ROAD	10240,0,0
	STAGE_END	STAGE_22
track_22:
; the night, behind a side road: winding, up and down, with an S that turns three times
	ROAD	5120,0,0
FOG_AT		equ	ROAD_LENGTH-1500		; (fog.s)
	ROAD	5120,3200,-120
	ROAD	3840,-3600,200
	ROAD	3840,0,500
FOG_LENGTH	equ	ROAD_LENGTH-FOG_AT
	ROAD	3584,-6200,0
	ROAD	3584,6400,0
	ROAD	3584,-6200,0
RAIN_AT		equ	ROAD_LENGTH
	ROAD	3840,0,-160
	ROAD	5120,4000,250
	ROAD	3840,-2800,0
	ROAD	5120,0,592
	ROAD	5120,-4200,350
	ROAD	3840,2400,-150
RAIN_LENGTH	equ	ROAD_LENGTH-RAIN_AT
	ROAD	10240,0,0
	STAGE_END	STAGE_23
track_23:
; between the volcanoes, behind the other: sharp bends over sharp crests
	ROAD	5120,0,0
	ROAD	3840,4200,-208
	ROAD	3840,0,560
	ROAD	3584,-6200,300
	ROAD	3840,3000,-160
	ROAD	3840,-4400,-160
	ROAD	3840,0,592
	ROAD	3584,6300,300
	ROAD	3584,-6300,0
	ROAD	3840,0,-208
	ROAD	3840,4600,500
	ROAD	3840,-3400,0
	ROAD	3840,0,560
	ROAD	4096,-4800,200
	ROAD	10240,0,0
	STAGE_END	STAGE_24
track_24:
; the moon: one crater rim after another, taken in the air
	ROAD	5120,0,0
	ROAD	5120,2200,592
	ROAD	3840,0,-208
	ROAD	3840,-4400,592
	ROAD	3840,0,-208
	ROAD	5120,5200,592
	ROAD	3840,-3000,-208
	ROAD	3840,0,592
	ROAD	3584,-6000,-100
	ROAD	3840,4800,592
	ROAD	3840,0,-208
	ROAD	5120,-2600,592
	ROAD	3584,6200,-208
	ROAD	3840,-5200,592
	ROAD	3840,0,-208
	ROAD	5120,3000,500
	ROAD	10240,0,0
	STAGE_END	STAGE_25
; beyond the finish
track_tail:
	ROAD	16384,0,0
	dc.w	0
track_starts:
	dc.l	track,track_1,track_2,track_3,track_4,track_5,track_6,track_7,track_8,track_9,track_10,track_11,track_12,track_13,track_14,track_15,track_16,track_17,track_18,track_19,track_20,track_21,track_22,track_23,track_24,track_tail

; for each stage its length, and the time it adds, in seconds. Without a mistake they take, in this order, about 39, 40, 53, 37, 47, 47, 14, 50, 42, 48, 36, 39, 36, 39, 39 and 42
STAGE_TIME	macro
	dc.l	\1
	dc.w	(\2)*50
	endm
stage_table:
	STAGE_TIME	STAGE_1,51
	STAGE_TIME	STAGE_2,45
	STAGE_TIME	STAGE_3,52
	STAGE_TIME	STAGE_4,44
	STAGE_TIME	STAGE_5,50
	STAGE_TIME	STAGE_6,50
	STAGE_TIME	STAGE_7,19
	STAGE_TIME	STAGE_8,49
	STAGE_TIME	STAGE_9,46
	STAGE_TIME	STAGE_10,50
	STAGE_TIME	STAGE_11,41
	STAGE_TIME	STAGE_12,43
	STAGE_TIME	STAGE_13,46
	STAGE_TIME	STAGE_14,43
	STAGE_TIME	STAGE_15,43
	STAGE_TIME	STAGE_16,46
	STAGE_TIME	STAGE_17,46
	STAGE_TIME	STAGE_18,46
	STAGE_TIME	STAGE_19,45
	STAGE_TIME	STAGE_20,46
	STAGE_TIME	STAGE_21,47
	STAGE_TIME	STAGE_22,46
	STAGE_TIME	STAGE_23,42
	STAGE_TIME	STAGE_24,44
	STAGE_TIME	STAGE_25,46
