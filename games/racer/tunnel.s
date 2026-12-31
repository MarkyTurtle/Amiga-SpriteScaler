; tunnel.s - a tunnel: the front playfield is a mask over the road
;
; Outside, it is a rock face, or a wall, with a black mouth in it. It grows until the mouth fills the screen. At that moment the whole screen gets the set's other
; colours (stages.s, look_wanted), in which the sky is the roof and everything fades into darkness instead of haze. Inside, ribs come past: a bar at
; each side, one along the roof, and two lamps. At the far end there is the sky, and under it the road beyond, which grow in the same way, and the colours go back.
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
RIB_SPACE	equ	448
RIBS		equ	5				; the most to be drawn
RIB_FAR		equ	2300
RIB_NEAR	equ	900				; lighter from here on
RIB_WIDE	equ	18
RIB_FAINT	equ	1500				; from here on only its lamps can be seen
STONES_SEEN	equ	2600				; how near it has to be for the small things on the rock,
FACE_NEAR	equ	2200				; and for all the steps of the mountain,
LAMPS_SEEN	equ	1800				; and the first lamps in the mouth
END_ASIDE	equ	60				; the far end is seen when it is no more than so many pixels to the side
NEAREST		equ	72				; what is nearer is not drawn
INSIDE_SEEN	equ	2000				; from here on the road can be seen through the mouth, more and more of it,
INSIDE_FACE	equ	1270				; if the rock covers the rest of those lines: it is at least so wide on each side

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
	dc.w	%010
	dc.w	9					; and the top of the pass
	dc.l	STAGE_10-TUNNEL_10_AT,TUNNEL_10_LENGTH,face_mountain
	dc.w	%100
	dc.w	17					; and under the hotels by the harbour
	dc.l	STAGE_18-TUNNEL_18_AT,TUNNEL_18_LENGTH,face_wall
	dc.w	%010
	dc.w	-1

signs_from:	dc.l	0				; no signs before a bend are nearer to the start of the race than this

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
	tst.b	big_things			; nothing new beside the road from here on; on a slow machine nothing beside the mountain at all
	beq	.no_more
	cmp.l	#Z_FAR,d0
	bge	.scenery
.no_more:
	st	no_scenery			; until the bike is out: then it comes from the horizon again, as everywhere
	move.l	d1,d2				; nor are there signs so near the end that they would be there all at once
	add.l	#Z_FAR,d2
	add.l	travelled,d2
	move.l	d2,signs_from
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
	bsr	at_the_wall
.not_in:
	move.l	d1,d0
.how_far:
	cmp.l	#Z_FAR,d0
	bge	.none
	move.w	d0,view_far
	bsr	mouth_open			; and the bikes on the road in there
	beq	.none
	move.l	tunnel_z(pc),d0
	move.w	#INSIDE_SEEN,d1
	sub.w	d0,d1
	add.w	d1,d1
	add.w	d1,d0
	cmp.w	#Z_FAR,d0
	ble	.not_so_far
	move.w	#Z_FAR,d0
.not_so_far:
	move.w	d0,view_far
.none:
	clr.w	look_time			; at once, in and out
	rts

; what is beside the road from here on cannot be passed. in: d0.l = distance to where that starts, HIT_Z or less. Changes d3
at_the_wall:
	move.l	#TUNNEL_X*256,max_across
	moveq	#0,d3				; has the bike got to the mouth just now, but beside it?
	move.w	d4,d3
	add.l	d0,d3
	cmp.l	#HIT_Z,d3
	ble	.not_there
	tst.b	playing
	beq	.not_there
	tst.w	crash
	bne	.not_there
	move.w	camera_x,d3
	bpl	.right
	neg.w	d3
.right:
	cmp.w	#WALL_X,d3
	ble	.not_there
	movem.l	d1/a0,-(sp)
	bsr	crash_start
	movem.l	(sp)+,d1/a0
.not_there:
	rts

; so many units, at this scale, in pixels. d7.w = scale. \2 = where to
SIZE	macro
	move.w	#(\1)*8,\2
	mulu	d7,\2
	swap	\2
	endm

; before the objects, in place of a second road. in: a1 = screen buffer, a4 = its clear list. The blitter must have finished. out: a4 moved on. Changes d0-d7/a0/a2-a3/a5
draw_tunnel:
	move.w	tunnel_on(pc),d0
	beq	.no_tunnel
	subq.w	#1,d0
	bne	.inside

; (these are never in the same place)
	bra	.outside
.no_tunnel:
	tst.w	bridge_on
	bne	draw_bridge
	bra	draw_bolt

; --- outside
.outside:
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
	bsr	fill_ready
	move.l	tunnel_face(pc),a3
	cmp.l	#FACE_NEAR,tunnel_z
	blt	.close
	move.l	(a3),a3				; the same with fewer parts
.close:
	addq.l	#4,a3
	movem.w	(a3)+,d0-d1/d3			; how wide and high it is
	moveq	#0,d2
	bsr	world_box
	bsr	clear_box
	movem.w	(a3)+,d0-d3			; and a narrower part on top of that
	tst.w	d3
	beq	.no_top
	bsr	world_box
	bsr	clear_box
.no_top:
	move.w	#-1,row_bottom
.step:
	movem.w	(a3)+,d0-d4			; from, to; bottom, top; which planes
	tst.w	d4
	beq	.steps_done
	cmp.w	row_bottom(pc),d2		; they come in rows, upwards
	beq	.same_row
	move.w	d2,row_bottom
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
	ble	.above				; this one is above the screen, and so are all the others
	add.w	ground(pc),d3
	move.w	d3,row_lines
	move.w	d2,row_lines+2
.same_row:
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
	movem.w	row_lines(pc),d2-d3
	bsr	fill_box
	bra	.step
.above:
	lea	10(a3),a3
	tst.w	-2(a3)
	bne	.above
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
	movem.w	(a3)+,d0-d4			; the dark, but not over the road
	bsr	world_box
	bsr	mouth_open
	beq	.all_dark
	cmp.w	#DAYLIGHT_LINE,d3
	ble	.all_dark
	move.w	#DAYLIGHT_LINE,d3
.all_dark:
	bsr	fill_box
	moveq	#3-1,d7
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
	bsr	fill_ready
	bsr	end_in_sight
	bne	.no_end
	move.w	#-TUNNEL_HALF,d0
	move.w	#TUNNEL_HALF,d1
	moveq	#0,d2
	move.w	#TUNNEL_HIGH,d3
	bsr	world_box
	movem.w	d0-d1,-(sp)
	cmp.w	#DAYLIGHT_LINE,d3		; the sky. Below it is the road beyond the end, for which tunnel_daylight has changed whole lines:
	ble	.sky
	move.w	#DAYLIGHT_LINE,d3
.sky:
	move.w	light(pc),d4
	bsr	.bar
	movem.w	(sp)+,d1/d7			; so the walls beside it have to be drawn
	moveq	#%001,d4
	moveq	#0,d0
	bsr	.beside
	move.w	d7,d0
	move.w	#SCREEN_W,d1
	bsr	.beside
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
; everything about it is worked out here at once: sizes on the screen, from the scale
	move.w	scale(pc),d7
	move.w	camera_x,d0
	muls	d7,d0
	lsl.l	#3,d0
	swap	d0
	neg.w	d0
	add.w	middle(pc),d0
	move.w	d0,rib_middle			; the middle of the tunnel, not of the screen
	SIZE	TUNNEL_HALF,d1
	move.w	d1,rib_half
	SIZE	TUNNEL_HIGH,d2
	neg.w	d2
	add.w	ground(pc),d2
	move.w	d2,rib_roof			; the line where the roof is
	cmp.w	#RIB_FAINT,d5
	bge	.roof
	mulu	d7,d6
	lsl.l	#3,d6
	swap	d6
	move.w	d6,-(sp)
	move.w	rib_middle(pc),d1		; left
	sub.w	rib_half(pc),d1
	ble	.no_left
	move.w	d1,d0
	sub.w	d6,d0
	move.w	ground(pc),d3
	bsr	.bar
.no_left:
	move.w	(sp)+,d1
	move.w	rib_middle(pc),d0		; right
	add.w	rib_half(pc),d0
	cmp.w	#SCREEN_W,d0
	bge	.roof
	add.w	d0,d1
	move.w	rib_roof(pc),d2
	move.w	ground(pc),d3
	bsr	.bar
.roof:						; the roof, with the lamps
	SIZE	16,d3
	add.w	rib_roof(pc),d3
	ble	.no_roof			; above the screen
	move.w	d3,rib_lamps+2
	SIZE	2,d2
	add.w	rib_roof(pc),d2
	move.w	d2,rib_lamps
	SIZE	14,d2
	neg.w	d2
	add.w	rib_roof(pc),d2
	move.w	rib_middle(pc),d0
	move.w	d0,d1
	sub.w	rib_half(pc),d0
	add.w	rib_half(pc),d1
	movem.w	d0-d2,-(sp)
	bsr	clear_box
	movem.w	(sp)+,d0-d2
	move.w	rib_roof(pc),d3
	bsr	fill_box
	moveq	#%110,d4
	SIZE	112,d0
	SIZE	64,d1
	movem.w	d0-d1,-(sp)
	neg.w	d0
	neg.w	d1
	add.w	rib_middle(pc),d0
	add.w	rib_middle(pc),d1
	movem.w	rib_lamps(pc),d2-d3
	bsr	fill_box
	movem.w	(sp)+,d0-d1
	exg	d0,d1
	add.w	rib_middle(pc),d0
	add.w	rib_middle(pc),d1
	movem.w	rib_lamps(pc),d2-d3
	bsr	fill_box
.no_roof:
	movem.l	(sp)+,d5/d7
	add.l	#RIB_SPACE,d5
	dbra	d7,.rib
.done:
	sf	over_light
	rts
.beside:
	move.w	#DAYLIGHT_LINE,d2
	move.w	end_ground(pc),d3
.bar:
	movem.w	d0-d3,-(sp)
	bsr	clear_box
	movem.w	(sp)+,d0-d3
	bra	fill_box

; is the far end near enough, and not behind the wall, around a bend? out: Z set if it can be seen, everything as from tunnel_scale, and end_ground. Changes d0-d1
end_in_sight:
	move.l	tunnel_end(pc),d0
	cmp.l	#TUNNEL_SEEN,d0
	bge	.not_seen
	bsr	tunnel_scale
	move.w	ground(pc),end_ground
	move.w	middle(pc),d0
	sub.w	centre_x,d0
	bpl	.to_the_right
	neg.w	d0
.to_the_right:
	cmp.w	#END_ASIDE,d0
	bgt	.not_seen
	moveq	#0,d0
	rts
.not_seen:
	moveq	#1,d0
	rts

; can the road be seen through the mouth? The set must have its colours for it, and the rock must reach both edges of the screen. out: Z set if not. Changes nothing else
mouth_open:
	movem.l	d0-d2,-(sp)
	moveq	#0,d2
	cmp.w	#1,tunnel_on
	bne	.known
	cmp.l	#INSIDE_SEEN,tunnel_z
	bge	.known
	move.w	place,d0
	cmp.w	set_loaded,d0
	bne	.known
	cmp.w	colours_shown,d0
	bne	.known
	move.w	fade_step,d0
	or.w	look_shown,d0
	or.w	hill,d0
	bne	.known
	move.w	#INSIDE_FACE,d0
	move.w	camera_x,d1			; what is to the left of the bike, and to the right. The nearer side counts
	bpl	.right
	neg.w	d1
.right:
	sub.w	d1,d0
	move.l	tunnel_z(pc),d1
	mulu	#(SCREEN_W/2+16)*256/256,d1	; (16: the road bends a little)
	lsr.l	#8,d1
	cmp.w	d1,d0
	ble	.known
	moveq	#1,d2
.known:
	tst.w	d2
	movem.l	(sp)+,d0-d2
	rts

; the road beyond the far end has the colours that it has outside, from the horizon to where the end stands. Called when a new copper list is complete. Changes d0-d5/d7/a0-a3
;
; The ground is colour 0, and so is the border of the screen, which should stay as dark as the tunnel. So on these lines colour 0 changes twice: to the tunnel's at the right edge of the picture,
; and to the outside's at the left edge. That takes another wait and another move, but a line has no more than its eight. So the moves have another order:
;
;	fc_wait		the right edge, a little earlier: the wall beside the opening hides that
;	fc_scroll	colour 0, the tunnel's
;	fc_modulo	as always
;	fc_colour0	BPLCON1
;	fc_colour10, 11	as always
;	fc_second	a wait for the left edge. There is no second road here
;	fc_colour9	colour 0, the other one. Colour 9 itself is set once, on the first of them in place of colour 11
;
; The line after the last has colour 0 first, too, for the right edge of the last.
;
; The road in the tunnel, seen through its mouth, is the same the other way round: the tunnel's colours between the edges, and the outside's in the border.
;
; floor.s does not know: it goes on writing the values where they were, each time, and they are moved afterwards.
DAYLIGHT_LINE	equ	HORIZON+FIRST_ROW
CLEARER		equ	14				; it has the colours of rows so much nearer, or it would be lost in the haze
RIGHT_EDGE	equ	$d9
LEFT_EDGE	equ	$3f
tunnel_daylight:
	move.l	back_copper,a0
	lea	copper_head_end-copper_head(a0),a0
	moveq	#0,d7				; d7 = lines
	bsr	mouth_open
	beq	.not_the_mouth
	move.l	tunnel_z(pc),d0
	bsr	tunnel_scale
	move.w	ground(pc),d7
	move.l	#INSIDE_SEEN,d0			; clearer and clearer, and at the mouth as it is in there
	sub.l	tunnel_z(pc),d0
	lsr.w	#6,d0
	move.l	tunnel_z(pc),d1
	sub.w	#TUNNEL_SWITCH,d1
	lsr.w	#5,d1
	cmp.w	d1,d0
	ble	.not_near
	move.w	d1,d0
.not_near:
	cmp.w	#CLEARER,d0
	ble	.not_clear
	moveq	#CLEARER,d0
.not_clear:
	move.w	d0,clearer
	lea	set_area,a1
	add.l	set_look(a1),a1
	move.l	a1,far_colours
	bra	.lines
.not_the_mouth:
	cmp.w	#2,tunnel_on
	bne	.known
	tst.w	look_shown
	beq	.known
	bsr	end_in_sight
	bne	.known
	move.w	#CLEARER,clearer
	move.l	#colours_new,far_colours
	move.w	end_ground(pc),d7
.lines:
	sub.w	#DAYLIGHT_LINE,d7
	bpl	.some
	moveq	#0,d7
.some:
	move.w	d7,d0
	add.w	#DAYLIGHT_LINE-FLOOR_FIRST,d0
	cmp.w	COLOURS_WRONG(a0),d0		; floor.s will have to put them back
	ble	.known
	move.w	d0,COLOURS_WRONG(a0)
.known:
	move.w	EDGE_LINES(a0),d1
	tst.w	d7
	beq	.none_now
	addq.w	#1,d7				; (with the one after the last)
.none_now:
	move.w	d7,EDGE_LINES(a0)
	lea	(DAYLIGHT_LINE-FLOOR_FIRST)*FLOOR_COPPER(a0),a0
	sub.w	d7,d1				; are there lines that were like this in this list, and are not any more?
	ble	.none_back
	move.w	d7,d0
	mulu	#FLOOR_COPPER,d0
	lea	(a0,d0.l),a3
	subq.w	#1,d1
.back:
	move.b	#$df,fc_wait+1(a3)		; (as in copper.s)
	move.w	#BPLCON1,fc_scroll(a3)
	move.w	#COLOR00,fc_colour0(a3)
	move.w	#COLOR00+11*2,fc_colour11(a3)
	move.w	#$1fe,fc_second(a3)
	move.w	#COLOR00+9*2,fc_colour9(a3)
	lea	FLOOR_COPPER(a3),a3
	dbra	d1,.back
.none_back:
	subq.w	#2,d7
	bmi	.done
	move.l	a0,-(sp)
	move.w	clearer(pc),d3
	move.w	d3,d0
	lsl.w	#4,d0				; (FAR_COLOURS)
	move.l	far_colours(pc),a1
	lea	sc_road+FIRST_ROW*FAR_COLOURS(a1),a1
	add.w	d0,a1
	move.l	road_floor+fl_rows,a2
	lea	FIRST_ROW*4(a2),a2
	move.w	camera_z,d2
	neg.w	d3
	add.w	#FAR_ROWS-FIRST_ROW,d3		; rows with colours of their own
	move.w	#((DAYLIGHT_LINE+$2c)<<8)|LEFT_EDGE,d4
.row:
	move.w	(a2),d0
	addq.l	#4,a2
	add.w	d2,d0
	move.l	a1,a3
	tst.b	d0				; the band, as in floor.s
	bpl.s	.even
	addq.l	#8,a3
.even:
	bsr.s	.right_edge
	move.l	4(a3),d0
	move.w	d0,fc_colour11+2(a0)
	swap	d0
	move.w	d0,fc_colour10+2(a0)
	move.w	d4,fc_second(a0)
	move.w	#$fffe,fc_second+2(a0)
	move.w	#COLOR00,fc_colour9(a0)
	move.w	(a3),fc_colour9+2(a0)
	add.w	#$100,d4
	lea	FLOOR_COPPER(a0),a0
	subq.w	#1,d3
	bmi.s	.near
	lea	FAR_COLOURS(a1),a1
.near:
	dbra	d7,.row
	bsr.s	.right_edge			; after the last: as it was, but for the order
	move.w	#$1fe,fc_second(a0)
	move.w	#COLOR00+9*2,fc_colour9(a0)
	move.l	(sp)+,a0
	move.w	#COLOR00+9*2,fc_colour11(a0)
	move.l	far_colours(pc),a1
	move.w	sc_road+FAR_ROWS*FAR_COLOURS+2(a1),fc_colour11+2(a0)
.done:
	rts
.right_edge:
	move.b	#RIGHT_EDGE,fc_wait+1(a0)
	move.w	fc_scroll+2(a0),d5
	move.w	#COLOR00,fc_scroll(a0)
	move.w	fc_colour0+2(a0),fc_scroll+2(a0)
	move.w	#BPLCON1,fc_colour0(a0)
	move.w	d5,fc_colour0+2(a0)
	rts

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
	lea	ROW_LEFT(a1,d2.l),a2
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
; in: as from world_box, d4.w = planes. The same. fill_ready has to be called before the first
fill_box:
	ON_SCREEN
	lea	first_masks,a0
	moveq	#15,d0
	and.w	d0,d6
	add.w	d6,d6				; (two words for each: fork.s)
	add.w	d6,d6
	move.w	(a0,d6.w),d6
	and.w	d0,d1
	add.w	d1,d1
	move.w	last_masks-first_masks(a0,d1.w),d1
	cmp.w	#6,d5				; a large one?
	blt	.small
	cmp.w	#16,d3
	bge	.large
.small:
	tst.b	over_light
	bne	.over
	move.w	#SCREEN_ROW,d2
	sub.w	d5,d2
	sub.w	d5,d2
	lsl.w	#6,d3
	or.w	d5,d3
	WAITBLIT
	move.w	d6,BLTAFWM(a6)
	move.w	d1,BLTALWM(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d2,BLTDMOD(a6)
	move.w	d4,d0
.plane:
	lsr.w	#1,d0
	bcc	.next_plane
	WAITBLIT
	move.l	a2,BLTCPTH(a6)
	move.l	a2,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
.next_plane:
	lea	PLANE_ROW(a2),a2
	tst.w	d0
	bne	.plane
.none:
	rts

; a large one: only its first and last word have to be read. The others are written, which takes half the time. In front of the light, zeros go to the planes that are not in d4
.large:
	movem.l	d4/d7/a3,-(sp)
	lsl.w	#6,d3				; d3 = lines, for BLTSIZE
	move.l	a2,a3				; a3 = where the inner part starts,
	cmp.w	#-1,d6
	beq	.whole_first
	addq.l	#2,a3
	subq.w	#1,d5				; d5 = its words
.whole_first:
	move.w	d5,d7
	cmp.w	#-1,d1
	beq	.whole_last
	subq.w	#1,d5
.whole_last:
	add.w	d7,d7
	lea	-2(a3,d7.w),a0			; a0 = the last word
	move.w	#SCREEN_ROW,d2
	sub.w	d5,d2
	sub.w	d5,d2				; d2 = its modulo
	or.w	d3,d5
	addq.w	#1,d3
	moveq	#1<<PLANES,d0			; (a bit that says when all are done)
	or.w	d4,d0
.large_plane:
	move.l	#$01ff03fa,d7			; BLTCON0 for the inner part, all ones, and for the edges
	lsr.w	#1,d0
	bcs	.this_large
	tst.b	over_light
	beq	.next_large
	move.l	#$0100030a,d7
.this_large:
	swap	d7
	WAITBLIT
	move.w	d7,BLTCON0(a6)
	swap	d7
	move.w	d2,BLTDMOD(a6)
	move.l	a3,BLTDPTH(a6)
	move.w	d5,BLTSIZE(a6)
	move.w	#SCREEN_ROW-2,d4
	cmp.w	#-1,d6
	beq	.no_first
	WAITBLIT
	move.w	d7,BLTCON0(a6)
	move.w	#-1,BLTALWM(a6)
	move.w	d6,BLTAFWM(a6)
	move.w	d4,BLTCMOD(a6)
	move.w	d4,BLTDMOD(a6)
	move.l	a2,BLTCPTH(a6)
	move.l	a2,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
.no_first:
	cmp.w	#-1,d1
	beq	.no_last
	WAITBLIT
	move.w	d7,BLTCON0(a6)
	move.w	#-1,BLTALWM(a6)
	move.w	d1,BLTAFWM(a6)
	move.w	d4,BLTCMOD(a6)
	move.w	d4,BLTDMOD(a6)
	move.l	a0,BLTCPTH(a6)
	move.l	a0,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
.no_last:
.next_large:
	lea	PLANE_ROW(a2),a2
	lea	PLANE_ROW(a3),a3
	lea	PLANE_ROW(a0),a0
	cmp.w	#1,d0
	bne	.large_plane
	WAITBLIT
	move.w	#$03fa,BLTCON0(a6)		; as fill_ready left it
	movem.l	(sp)+,d4/d7/a3
	rts

; in front of the light at the far end: the bits that are not in d4 go
.over:
	move.w	#SCREEN_ROW,d2
	sub.w	d5,d2
	sub.w	d5,d2
	lsl.w	#6,d3
	or.w	d5,d3
	WAITBLIT
	move.w	d6,BLTAFWM(a6)
	move.w	d1,BLTALWM(a6)
	move.w	d2,BLTCMOD(a6)
	move.w	d2,BLTDMOD(a6)
	moveq	#0,d0
.over_plane:
	move.w	#$030a,d1			; C, but not where A is
	btst	d0,d4
	beq	.take_away
	move.w	#$03fa,d1
.take_away:
	WAITBLIT
	move.w	d1,BLTCON0(a6)
	move.l	a2,BLTCPTH(a6)
	move.l	a2,BLTDPTH(a6)
	move.w	d3,BLTSIZE(a6)
	lea	PLANE_ROW(a2),a2
	addq.w	#1,d0
	cmp.w	#PLANES,d0
	blt	.over_plane
	WAITBLIT
	move.w	#$03fa,BLTCON0(a6)
	rts

; what the blitter needs for all of them
fill_ready:
	WAITBLIT
	move.l	#$03fa0000,BLTCON0(a6)		; D = A or C, where A is all ones, but for the masks
	move.w	#$ffff,BLTADAT(a6)
	rts

clearer:	dc.w	0				; what is seen of the road through the mouth or the far end: from which row its colours are,
far_colours:	dc.l	colours_new			; and of which colours
end_ground:	dc.w	0				; the line where the far end stands
row_bottom:	dc.w	0
row_lines:	dc.w	0,0				; top and bottom of the row
rib_middle:	dc.w	0
rib_half:	dc.w	0
rib_roof:	dc.w	0
rib_lamps:	dc.w	0,0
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

; what the mouth is in: a simpler one for far away; left, right, top of its lower part; left, right, bottom, top of the narrower one above, or 0s;
; then the parts of it, which must not overlap, row by row upwards; then what lies on them
face_mountain:						; a shaded side and a lit one, and snow from half way up
	dc.l	face_mountain_far
	dc.w	-1500,1420,465
	dc.w	-830,720,465,985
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
; two rows in one
face_mountain_far:
	dc.l	0
	dc.w	-1465,1375,510
	dc.w	-680,625,510,985
	dc.w	-1465,-214,0,120,%010
	dc.w	214,1375,0,120,%010
	dc.w	-1370,-214,120,224,%010
	dc.w	214,1270,120,224,%010
	dc.w	-1190,1110,224,325,%010
	dc.w	-1190,-15,224,325,%001
	dc.w	-1010,955,325,415,%010
	dc.w	-1010,30,325,415,%001
	dc.w	-860,785,415,510,%010
	dc.w	-860,0,415,510,%001
	dc.w	-680,-300,510,600,%100
	dc.w	-300,625,510,600,%010
	dc.w	-300,30,510,600,%001
	dc.w	-530,-15,600,690,%100
	dc.w	-15,455,600,690,%011
	dc.w	-390,15,690,780,%100
	dc.w	15,315,690,780,%011
	dc.w	-262,-10,780,865,%100
	dc.w	-10,202,780,865,%011
	dc.w	-125,13,865,985,%100
	dc.w	13,80,865,985,%011
	dc.w	0,0,0,0,0
	dc.w	0,0,0,0,0
face_wall:
	dc.l	face_wall
	dc.w	-1500,1500,372
	dc.w	0,0,0,0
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
