; tunnel.s - a tunnel: the front playfield is a mask over the road
;
; Outside, it is a rock face, or a wall, with a black mouth in it. It grows until the mouth fills the screen. At that moment the whole screen gets the set's other
; colours (stages.s, look_wanted), in which the sky is the roof and everything fades into darkness instead of haze. Inside, ribs come past: a bar at
; each side, one along the roof, and two lamps. At the far end there is daylight, which grows in the same way, and the colours go back.
;
; It is all rectangles, filled by the blitter, one plane at a time. They are only ever added to what is there, so a colour costs as many blits as it has bits,
; and nothing is drawn twice, but for the ribs in front of the far end. Nothing beyond the mouth or the far end is shown (view_far), and nothing stands beside the road from one to the other.
;
; Everything is worked out from the distance, like the roadworks.

TUNNEL_SEEN	equ	4400				; from how far away it can be seen,
TUNNEL_SWITCH	equ	256				; and where the mouth is when it fills the screen
TUNNEL_HALF	equ	190				; from the middle to the wall,
TUNNEL_HIGH	equ	200				; and to the roof
TUNNEL_EDGE	equ	24				; the stones around the mouth
TUNNEL_X	equ	166				; how far to the side the bike can go in there
WALL_X		equ	174				; and who is further out than this when he gets there hits the wall
RIB_SPACE	equ	384
RIBS		equ	6				; the most to be drawn
RIB_FAR		equ	2300
RIB_NEAR	equ	900				; lighter from here on
RIB_WIDE	equ	18
RIB_FAINT	equ	1500				; from here on only its lamps can be seen
STONES_SEEN	equ	2600				; how near it has to be for the small things on the rock,
LAMPS_SEEN	equ	1800				; and the first lamps in the mouth
END_ASIDE	equ	60				; the far end is seen when it is no more than so many pixels to the side
NEAREST		equ	72				; what is nearer is not drawn

	rsreset
tn_place	rs.w	1
tn_from		rs.l	1				; from the mouth to the end of the stage
tn_length	rs.l	1
tn_face		rs.l	1
tn_light	rs.w	1				; planes: what is seen through the far end
TUNNEL		rs.b	0
tunnels:
	dc.w	2					; through a mountain in the snow
	dc.l	STAGE_3-TUNNEL_3_AT,TUNNEL_3_LENGTH,face_mountain
	dc.w	%100
	dc.w	4					; and under the city
	dc.l	STAGE_5-TUNNEL_5_AT,TUNNEL_5_LENGTH,face_wall
	dc.w	%101
	dc.w	-1

; how far is it? Called when travelled is up to date. in: d4.w = distance this time. Changes d0-d3/a0
tunnel_update:
	clr.w	tunnel_on
	tst.w	phase
	beq	.none
	lea	tunnels(pc),a0
	move.w	place,d2
.find:
	move.w	(a0),d0
	bmi	.none
	cmp.w	d0,d2
	beq	.found
	lea	TUNNEL(a0),a0
	bra	.find
.found:
	move.l	checkpoint,d0
	sub.l	tn_from(a0),d0
	sub.l	travelled,d0			; d0 = distance to the mouth,
	cmp.l	#TUNNEL_SEEN,d0
	bge	.none
	move.l	tn_length(a0),d1
	add.l	d0,d1				; d1 = and to the far end
	cmp.l	#TUNNEL_SWITCH,d1
	ble	.none
	move.l	d0,tunnel_z
	move.l	d1,tunnel_end
	move.l	tn_face(a0),tunnel_face
	move.w	tn_light(a0),light
	cmp.l	#Z_FAR,d0
	bge	.scenery
	cmp.l	#Z_FAR-100,d1
	blt	.scenery
	st	no_scenery
.scenery:
	cmp.l	#TUNNEL_SWITCH,d0
	ble	.inside
	move.w	#1,tunnel_on
	bra	.how_far
.inside:
	move.w	#2,tunnel_on
	move.w	#1,look_wanted
	cmp.l	#HIT_Z,d0
	bgt	.not_in
	move.l	#TUNNEL_X*256,max_across
	moveq	#0,d3				; has the bike got to the mouth just now, but beside it?
	move.w	d4,d3
	add.l	d0,d3
	cmp.l	#HIT_Z,d3
	ble	.not_in
	tst.b	playing
	beq	.not_in
	tst.w	crash
	bne	.not_in
	move.w	camera_x,d3
	bpl	.right
	neg.w	d3
.right:
	cmp.w	#WALL_X,d3
	ble	.not_in
	movem.l	d1/a0,-(sp)
	bsr	crash_start
	movem.l	(sp)+,d1/a0
.not_in:
	move.l	d1,d0
.how_far:
	cmp.l	#Z_FAR,d0
	bge	.none
	move.w	d0,view_far
.none:
	clr.w	look_time			; at once, in and out
	rts

; before the objects, in place of a second road. in: a1 = screen buffer, a4 = its clear list. The blitter must have finished. out: a4 moved on. Changes d0-d7/a0/a2-a3/a5
draw_tunnel:
	move.w	tunnel_on(pc),d0
	beq	draw_bolt			; (never in the same place)
	subq.w	#1,d0
	bne	.inside

; --- outside
	move.l	tunnel_z(pc),d0
	bsr	tunnel_scale
	move.w	#TUNNEL_SEEN,d0			; far away it comes up from behind the horizon
	sub.w	tunnel_z+2(pc),d0
	lsr.w	#2,d0
	cmp.w	#256,d0
	bge	.risen
	mulu	rise(pc),d0
	lsr.l	#8,d0
	move.w	d0,rise
.risen:
	move.l	tunnel_face(pc),a3
	movem.w	(a3)+,d0-d1/d3			; how wide and high it is
	moveq	#0,d2
	bsr	world_box
	bsr	clear_box
.step:
	movem.w	(a3)+,d0-d4			; from, to; bottom, top; which planes
	tst.w	d4
	beq	.steps_done
	bsr	world_fill
	bra	.step
.steps_done:
	cmp.l	#STONES_SEEN,tunnel_z
	bge	.stones_done
.stone:
	movem.w	(a3)+,d0-d4			; and lighter or darker parts: which planes
	tst.w	d4
	beq	.stones_done
	bsr	world_fill
	bra	.stone
.stones_done:
	lea	mouth(pc),a3
	moveq	#4-1,d7
.part:
	movem.w	(a3)+,d0-d4
	bsr	world_fill
	dbra	d7,.part
	cmp.l	#LAMPS_SEEN,tunnel_z
	bge	.nothing
	moveq	#3-1,d7				; the first lamps can be seen in the dark
	move.l	tunnel_z(pc),d0
.glimpse:
	add.l	#RIB_SPACE,d0
	move.l	d0,-(sp)
	bsr	tunnel_scale
	moveq	#%010,d4
	bsr	lamps
	move.l	(sp)+,d0
	dbra	d7,.glimpse
.nothing:
	rts

; --- inside
.inside:
	move.l	tunnel_end(pc),d0
	cmp.l	#TUNNEL_SEEN,d0
	bge	.no_end
	bsr	tunnel_scale
	move.w	middle(pc),d0			; not while it is behind the wall, around a bend
	sub.w	centre_x,d0
	bpl	.to_the_right
	neg.w	d0
.to_the_right:
	cmp.w	#END_ASIDE,d0
	bgt	.no_end
	move.w	#-TUNNEL_HALF,d0
	move.w	#TUNNEL_HALF,d1
	moveq	#0,d2
	move.w	#TUNNEL_HIGH,d3
	bsr	world_box
	movem.w	d0-d3,-(sp)
	bsr	clear_box
	movem.w	(sp)+,d0-d3
	move.w	light(pc),d4
	bsr	fill_box
	st	over_light
.no_end:
	move.l	tunnel_z(pc),d5			; the first rib is the mouth itself
	cmp.l	#NEAREST,d5
	bge	.first
	move.l	#NEAREST+RIB_SPACE-1,d0		; the next one that is not too near
	sub.l	d5,d0
	divu	#RIB_SPACE,d0
	mulu	#RIB_SPACE,d0
	add.l	d0,d5
.first:
	moveq	#RIBS-1,d7
.rib:
	cmp.l	#RIB_FAR,d5
	bge	.done
	cmp.l	tunnel_end(pc),d5
	bge	.done
	move.l	d5,d0
	bsr	tunnel_scale
	moveq	#RIB_WIDE,d6
	moveq	#%010,d4
	cmp.l	tunnel_z(pc),d5
	bne	.not_mouth
	move.w	#400,d6				; the wall outside
.not_mouth:
	cmp.w	#RIB_NEAR,d5
	bge	.dark
	moveq	#%011,d4
.dark:
	movem.l	d5/d7,-(sp)
	cmp.w	#RIB_FAINT,d5
	bge	.roof
	move.w	#-TUNNEL_HALF,d1
	move.w	d1,d0
	sub.w	d6,d0
	move.w	d6,-(sp)
	bsr	.bar
	move.w	(sp)+,d6
	move.w	#TUNNEL_HALF,d0
	move.w	d0,d1
	add.w	d6,d1
	bsr	.bar
.roof:
	move.w	#-TUNNEL_HALF,d0
	move.w	#TUNNEL_HALF,d1
	move.w	#TUNNEL_HIGH-16,d2		; the roof, with the lamps
	move.w	#TUNNEL_HIGH+14,d3
	bsr	world_box
	bsr	clear_box
	beq	.no_roof
	move.w	#-TUNNEL_HALF,d0
	move.w	#TUNNEL_HALF,d1
	move.w	#TUNNEL_HIGH,d2
	move.w	#TUNNEL_HIGH+14,d3
	bsr	world_fill
	moveq	#%110,d4
	bsr	lamps
.no_roof:
	movem.l	(sp)+,d5/d7
	add.l	#RIB_SPACE,d5
	dbra	d7,.rib
.done:
	sf	over_light
	rts
.bar:
	moveq	#0,d2
	move.w	#TUNNEL_HIGH,d3
	bsr	world_box
	movem.w	d0-d3,-(sp)
	bsr	clear_box
	movem.w	(sp)+,d0-d3
	bra	fill_box

; two of them, at the distance of tunnel_scale. d4.w = planes. Changes d0-d3/d5-d6/a0/a2
lamps:
	moveq	#-112,d0
	moveq	#-64,d1
	bsr	.one
	moveq	#64,d0
	moveq	#112,d1
.one:
	move.w	#TUNNEL_HIGH-16,d2
	move.w	#TUNNEL_HIGH-2,d3
	bra	world_fill

; everything from now on is this far away. in: d0.l = NEAREST or more. Changes d0-d1
tunnel_scale:
	move.l	#1<<21,d1
	divu	d0,d1
	move.w	d1,scale
	move.w	d1,rise
	muls	bend,d0				; follow the road, as the objects do
	swap	d0
	add.w	centre_x,d0
	move.w	d0,middle
	mulu	#ROAD_HEIGHT,d1
	lsl.l	#3,d1
	swap	d1
	add.w	horizon,d1
	move.w	d1,ground
	rts

; the place on the screen of a rectangle that stands across the road. in: d0.w, d1.w = left and right, from the middle of the road, d2.w, d3.w = bottom and top, from the ground
; out: d0.w = left, d1.w = right, d2.w = top, d3.w = bottom; right and bottom are the first beyond it. Changes d5
world_box:
	move.w	scale(pc),d5
	sub.w	camera_x,d0
	muls	d5,d0
	lsl.l	#3,d0
	swap	d0
	add.w	middle(pc),d0
	sub.w	camera_x,d1
	muls	d5,d1
	lsl.l	#3,d1
	swap	d1
	add.w	middle(pc),d1
	move.w	rise(pc),d5
	mulu	d5,d2
	lsl.l	#3,d2
	swap	d2
	mulu	d5,d3
	lsl.l	#3,d3
	swap	d3
	neg.w	d2
	neg.w	d3
	add.w	ground(pc),d2
	add.w	ground(pc),d3
	exg	d2,d3
	rts

; what of a rectangle is on the screen. in: as from world_box. out: d0.w = first word, d1.w = last pixel, d5.w = words, d2.w = first line, d3.w = lines, d6.w = first pixel, or .none.  Changes a2
ON_SCREEN	macro
	tst.w	d0
	bpl.s	.left\@
	moveq	#0,d0
.left\@:
	cmp.w	#SCREEN_W,d1
	ble.s	.right\@
	move.w	#SCREEN_W,d1
.right\@:
	tst.w	d2
	bpl.s	.top\@
	moveq	#0,d2
.top\@:
	cmp.w	#SCREEN_H,d3
	ble.s	.bottom\@
	move.w	#SCREEN_H,d3
.bottom\@:
	sub.w	d2,d3
	ble	.none
	cmp.w	d0,d1
	ble	.none
	subq.w	#1,d1
	move.w	d0,d6
	lsr.w	#4,d0
	move.w	d1,d5
	lsr.w	#4,d5
	sub.w	d0,d5
	addq.w	#1,d5
	mulu	#SCREEN_ROW,d2
	lea	GUARD_WORDS*2(a1,d2.l),a2
	add.w	d0,a2
	add.w	d0,a2
	endm

; one to be cleared before this buffer is used again. in: as from world_box, a4 = clear list. out: Z set if none of it is on the screen. Changes d0-d3/d5-d6/a2/a4
clear_box:
	ON_SCREEN
	move.l	a2,(a4)+
	move.w	#PLANE_ROW,d0
	sub.w	d5,d0
	sub.w	d5,d0
	move.w	d0,(a4)+
	mulu	#PLANES*64,d3
	add.w	d5,d3
	move.w	d3,(a4)+			; (never 0)
	rts
.none:
	moveq	#0,d0
	rts

; add some bits to the colours in it. in: as for world_box, d4.w = planes. Changes d0-d3/d5-d6/a0/a2
world_fill:
	bsr	world_box
; in: as from world_box, d4.w = planes. The same
fill_box:
	ON_SCREEN
	lea	first_masks,a0
	moveq	#15,d0
	and.w	d0,d6
	add.w	d6,d6
	move.w	(a0,d6.w),d6
	and.w	d0,d1
	add.w	d1,d1
	move.w	last_masks-first_masks(a0,d1.w),d1
	move.w	#SCREEN_ROW,d2
	sub.w	d5,d2
	sub.w	d5,d2
	lsl.w	#6,d3
	or.w	d5,d3
	WAITBLIT
	move.l	#$03fa0000,BLTCON0(a6)		; D = A or C, where A is all ones, but for the masks
	move.w	#$ffff,BLTADAT(a6)
	move.w	d6,BLTAFWM(a6)
	move.w	d1,BLTALWM(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d2,BLTDMOD(a6)
	moveq	#0,d0
.plane:
	btst	d0,d4
	beq.s	.not_this
	WAITBLIT
	move.w	#$03fa,BLTCON0(a6)
.go:
	move.l	a2,BLTCPTH(a6)
	move.l	a2,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
.next_plane:
	lea	PLANE_ROW(a2),a2
	addq.w	#1,d0
	cmp.w	#PLANES,d0
	blt.s	.plane
.none:
	rts
.not_this:
	tst.b	over_light
	beq.s	.next_plane
	WAITBLIT
	move.w	#$030a,BLTCON0(a6)		; C, but not where A is
	bra.s	.go

tunnel_on:	dc.w	0				; 1: its mouth is ahead, 2: inside
tunnel_z:	dc.l	0				; to the mouth, negative beyond it
tunnel_end:	dc.l	0				; to the far end
tunnel_face:	dc.l	face_mountain
light:		dc.w	0
over_light:	dc.w	0				; the far end has been drawn, so what is in front of it must take its bits away
scale:		dc.w	0				; 2^21 / z, for what is being drawn,
rise:		dc.w	0				; the same for heights,
middle:		dc.w	0				; the column of the middle of the road there,
ground:		dc.w	0				; and the line of the ground

EDGE		equ	TUNNEL_HALF+TUNNEL_EDGE
HIGH_EDGE	equ	TUNNEL_HIGH+TUNNEL_EDGE
; from, to, bottom, top, planes
mouth:
	dc.w	-TUNNEL_HALF,TUNNEL_HALF,0,TUNNEL_HIGH,%001
	dc.w	-EDGE,-TUNNEL_HALF,0,TUNNEL_HIGH,%011
	dc.w	TUNNEL_HALF,EDGE,0,TUNNEL_HIGH,%011
	dc.w	-EDGE,EDGE,TUNNEL_HIGH,HIGH_EDGE,%011

; what the mouth is in: left, right, top; then the parts of it, which must not overlap; then what lies on them
face_mountain:						; a shaded side and a lit one, and snow from half way up
	dc.w	-1500,1420,985
	dc.w	-1500,-214,0,60,%010
	dc.w	214,1420,0,60,%010
	dc.w	-1430,-214,60,120,%010
	dc.w	214,1330,60,120,%010
	dc.w	-1370,-214,120,224,%010
	dc.w	214,1270,120,224,%010
	dc.w	-1230,1130,224,275,%010
	dc.w	-1230,-60,224,275,%001
	dc.w	-1150,1090,275,325,%010
	dc.w	-1150,30,275,325,%001
	dc.w	-1040,1010,325,370,%010
	dc.w	-1040,-10,325,370,%001
	dc.w	-985,900,370,415,%010
	dc.w	-985,70,370,415,%001
	dc.w	-890,850,415,465,%010
	dc.w	-890,40,415,465,%001
	dc.w	-830,-780,465,510,%100
	dc.w	-780,720,465,510,%010
	dc.w	-780,-40,465,510,%001
	dc.w	-700,-99,510,555,%011
	dc.w	-99,0,510,555,%100
	dc.w	0,690,510,555,%010
	dc.w	-660,-511,555,600,%100
	dc.w	-511,560,555,600,%010
	dc.w	-511,60,555,600,%001
	dc.w	-590,20,600,645,%100
	dc.w	20,470,600,645,%011
	dc.w	-470,-50,645,690,%100
	dc.w	-50,440,645,690,%011
	dc.w	-430,-10,690,735,%100
	dc.w	-10,330,690,735,%011
	dc.w	-345,40,735,780,%100
	dc.w	40,300,735,780,%011
	dc.w	-310,10,780,825,%100
	dc.w	10,215,780,825,%011
	dc.w	-215,-30,825,865,%100
	dc.w	-30,190,825,865,%011
	dc.w	-180,10,865,905,%100
	dc.w	10,115,865,905,%011
	dc.w	-120,20,905,945,%100
	dc.w	20,85,905,945,%011
	dc.w	-70,10,945,985,%100
	dc.w	10,40,945,985,%011
	dc.w	0,0,0,0,0
; ledges and cracks: only one bit more
	dc.w	-420,-280,60,76,%001
	dc.w	290,400,130,146,%001
	dc.w	-700,-480,170,190,%001
	dc.w	520,760,40,60,%001
	dc.w	-980,-820,90,108,%001
	dc.w	860,1010,150,168,%001
	dc.w	180,360,262,276,%001
	dc.w	420,560,340,356,%001
	dc.w	120,290,430,446,%001
	dc.w	0,0,0,0,0
face_wall:
	dc.w	-1500,1500,372
	dc.w	-1500,-EDGE,0,HIGH_EDGE,%010
	dc.w	EDGE,1500,0,HIGH_EDGE,%010
	dc.w	-1500,1500,HIGH_EDGE,340,%010
	dc.w	0,0,0,0,0
	dc.w	-1500,1500,340,360,%100			; a parapet,
	dc.w	-200,-140,264,300,%100			; lit signs over the lanes,
	dc.w	-30,30,264,300,%100
	dc.w	140,200,264,300,%100
	dc.w	-1500,-EDGE-30,150,164,%101		; and strips along the walls
	dc.w	EDGE+30,1500,150,164,%101
	dc.w	-460,-440,0,150,%001
	dc.w	440,460,0,150,%001
	dc.w	-760,-740,0,150,%001
	dc.w	740,760,0,150,%001
	dc.w	0,0,0,0,0
