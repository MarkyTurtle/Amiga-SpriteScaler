; music.s - a ProTracker module on two of the four sound channels, 0 and 1. engine/tools/make_module.py gets it ready
;
; A game that wants it sets MUSIC, MUSIC equ 1, before it includes engine.s. The vertical blank's interrupt plays it, so it keeps time whatever the game is
; doing. The game may do what it likes with channels 2 and 3, and with all four while there is no music.
;
; To start a sample, its channel must be off for a moment. The interrupt turns it off, and the copper turns it on again when it
; gets to SWITCH_LINE (copper_music in engine.s), so nothing has to wait. The address of the loop is given in the next tick.

AUD0		equ	$0a0				; the other channels are $10 apart
AUDLEN		equ	$4				; from there
AUDPER		equ	$6
AUDVOL		equ	$8
MUSIC_FULL	equ	64				; music_volume

	rsreset
sa_start	rs.l	1				; as make_module.py makes them
sa_loop		rs.l	1
sa_length	rs.w	1
sa_looped	rs.w	1
sa_volume	rs.w	1
		rs.w	1
SAMPLE		rs.b	0

	rsreset
mc_sample	rs.l	1
mc_period	rs.w	1
mc_volume	rs.w	1
mc_effect	rs.b	1
mc_param	rs.b	1
mc_target	rs.w	1				; where a slide to a note goes,
mc_slides	rs.w	1				; and how fast
mc_vibrato	rs.w	1				; how fast and how deep, a byte each
mc_wave		rs.w	1				; how far through it
mc_offset	rs.w	1				; in the sample, in words
mc_begins	rs.b	1				; a note begins in this tick
mc_looping	rs.b	1				; its loop has still to be set
MUSIC_CHANNEL	rs.b	0

; from the first position. a6 = CUSTOM. Changes d0/a0
music_start:
	bsr	music_stop
	lea	music_channels(pc),a0
	moveq	#MUSIC_CHANNEL*2/2-1,d0
.clear:
	clr.w	(a0)+
	dbra	d0,.clear
	move.l	#music_samples,music_channels+mc_sample
	move.l	#music_samples,music_channels+MUSIC_CHANNEL+mc_sample
	clr.w	music_position
	move.l	music_positions,music_row
	clr.w	music_rows
	move.w	#6,music_speed
	move.w	#1,music_wait
	move.w	#MUSIC_FULL,music_volume
	st	music_on
	rts

; Changes nothing
music_stop:
	sf	music_on
	clr.w	AUD0+AUDVOL(a6)
	clr.w	AUD0+$10+AUDVOL(a6)
	rts

; from the vertical blank's interrupt. Changes nothing
music_tick:
	tst.b	music_silent			; a module without a sound in it
	bne	.off
	tst.b	music_on
	beq	.off
	movem.l	d0-d7/a0-a6,-(sp)
	lea	CUSTOM,a6
	move.w	#$8200,copper_music+2		; nothing to turn on
	lea	music_channels(pc),a5		; the loops of what began last time
	lea	AUD0(a6),a4
	moveq	#2-1,d7
.loops:
	tst.b	mc_looping(a5)
	beq.s	.no_loop
	sf	mc_looping(a5)
	move.l	mc_sample(a5),a0
	move.l	sa_loop(a0),(a4)
	move.w	sa_looped(a0),AUDLEN(a4)
.no_loop:
	lea	MUSIC_CHANNEL(a5),a5
	lea	$10(a4),a4
	dbra	d7,.loops

	subq.w	#1,music_wait
	bne	.same_row
	move.w	music_speed,music_wait
	move.w	#-1,music_jump
	move.l	music_row,a3
	lea	music_channels(pc),a5
	bsr	read_cell
	lea	MUSIC_CHANNEL(a5),a5
	bsr	read_cell
	move.l	a3,music_row
	addq.w	#1,music_rows
	move.w	music_jump,d0
	bpl.s	.go_there
	cmp.w	#64,music_rows
	blt.s	.sound
	move.w	music_position,d0
	addq.w	#1,d0
.go_there:
	cmp.w	#MUSIC_POSITIONS,d0
	blt.s	.not_the_end
	moveq	#0,d0
.not_the_end:
	move.w	d0,music_position
	clr.w	music_rows
	add.w	d0,d0
	add.w	d0,d0
	lea	music_positions,a0
	move.l	(a0,d0.w),music_row
	bra.s	.sound
.same_row:
	lea	music_channels(pc),a5
	bsr	go_on
	lea	MUSIC_CHANNEL(a5),a5
	bsr	go_on

; what the two channels do now
.sound:
	lea	music_channels(pc),a5
	lea	AUD0(a6),a4
	moveq	#0,d6				; d6 = channels to turn off and on
	moveq	#0,d7
.channel:
	move.w	mc_period(a5),d0
	bsr	played_period
	move.w	d0,AUDPER(a4)
	move.w	mc_volume(a5),d0
	mulu	music_volume,d0
	lsr.w	#6,d0
	move.w	d0,AUDVOL(a4)
	tst.b	mc_begins(a5)
	beq.s	.goes_on
	sf	mc_begins(a5)
	st	mc_looping(a5)
	bset	d7,d6
	move.l	mc_sample(a5),a0
	moveq	#0,d0
	move.w	mc_offset(a5),d0
	clr.w	mc_offset(a5)
	move.w	sa_length(a0),d1
	sub.w	d0,d1
	bgt.s	.in_sample
	moveq	#0,d0
	move.w	sa_length(a0),d1
.in_sample:
	add.l	d0,d0
	add.l	sa_start(a0),d0
	move.l	d0,(a4)
	move.w	d1,AUDLEN(a4)
.goes_on:
	lea	MUSIC_CHANNEL(a5),a5
	lea	$10(a4),a4
	addq.w	#1,d7
	cmp.w	#2,d7
	bne	.channel
	tst.w	d6
	beq.s	.done
	move.w	d6,DMACON(a6)
	or.w	#$8200,d6
	move.w	d6,copper_music+2
	move.l	VPOSR(a6),d0			; has the copper been there already? Then do it here
	and.l	#$1ff00,d0
	cmp.l	#(SWITCH_LINE-1)<<8,d0
	bcs.s	.done
	moveq	#6-1,d1				; for that the channels must have been off for a few lines
.wait:
	move.b	VPOSR+2(a6),d0
.same_line:
	cmp.b	VPOSR+2(a6),d0
	beq.s	.same_line
	dbra	d1,.wait
	move.w	d6,DMACON(a6)
	move.w	#$8200,copper_music+2
.done:
	movem.l	(sp)+,d0-d7/a0-a6
.off:
	rts

; one channel's part of a row, at a3. a5 = MUSIC_CHANNEL. Moves a3 on. Changes d0-d3/a0
read_cell:
	clr.w	mc_effect(a5)			; (and the parameter)
	clr.w	mc_offset(a5)
	moveq	#0,d3
	move.b	(a3)+,d3			; d3 = what there is
	btst	#6,d3
	beq.s	.no_sample
	moveq	#31,d0
	and.w	d3,d0
	mulu	#SAMPLE,d0
	lea	music_samples,a0
	add.w	d0,a0
	move.l	a0,mc_sample(a5)
	move.w	sa_volume(a0),mc_volume(a5)
.no_sample:
	moveq	#0,d2				; d2 = period, or 0
	btst	#7,d3
	beq.s	.no_note
	move.b	(a3)+,d2
	lsl.w	#8,d2
	move.b	(a3)+,d2
.no_note:
	moveq	#0,d0
	moveq	#0,d1
	btst	#5,d3
	beq.s	.no_effect
	move.b	(a3)+,d0			; d0 = effect, d1 = parameter
	move.b	(a3)+,d1
	move.b	d0,mc_effect(a5)
	move.b	d1,mc_param(a5)
.no_effect:
	tst.w	d2
	beq.s	.note_done
	cmp.b	#3,d0
	beq.s	.slide_to
	cmp.b	#5,d0
	beq.s	.slide_to
	move.w	d2,mc_period(a5)
	clr.w	mc_wave(a5)
	st	mc_begins(a5)
	bra.s	.note_done
.slide_to:
	move.w	d2,mc_target(a5)
.note_done:
	cmp.b	#$f,d0
	beq.s	.speed
	cmp.b	#$c,d0
	beq.s	.volume
	cmp.b	#3,d0
	beq.s	.slides
	cmp.b	#4,d0
	beq.s	.vibrato
	cmp.b	#9,d0
	beq.s	.offset
	cmp.b	#$b,d0
	beq.s	.jump
	cmp.b	#$d,d0
	beq.s	.break
	cmp.b	#$e1,d0
	beq.s	.fine_up
	cmp.b	#$e2,d0
	beq.s	.fine_down
	cmp.b	#$ea,d0
	beq.s	.louder
	cmp.b	#$eb,d0
	beq.s	.softer
	rts
.speed:
	move.w	d1,music_speed
	move.w	d1,music_wait
	rts
.volume:
	move.w	d1,mc_volume(a5)
	bra.s	check_volume
.slides:
	tst.w	d1
	beq.s	.same
	move.w	d1,mc_slides(a5)
.same:
	rts
.vibrato:
	move.w	d1,d0
	lsr.w	#4,d0
	beq.s	.same_rate
	move.b	d0,mc_vibrato(a5)
.same_rate:
	and.w	#15,d1
	beq.s	.same
	move.b	d1,mc_vibrato+1(a5)
	rts
.offset:
	lsl.w	#7,d1
	move.w	d1,mc_offset(a5)
	rts
.jump:
	move.w	d1,music_jump
	rts
.break:
	move.w	music_position,d0
	addq.w	#1,d0
	move.w	d0,music_jump
	rts
.fine_up:
	neg.w	d1
.fine_down:
	add.w	d1,mc_period(a5)
	bra.s	check_period
.softer:
	neg.w	d1
.louder:
	add.w	d1,mc_volume(a5)
check_volume:
	tst.w	mc_volume(a5)
	bpl.s	.not_low
	clr.w	mc_volume(a5)
.not_low:
	cmp.w	#64,mc_volume(a5)
	ble.s	.not_high
	move.w	#64,mc_volume(a5)
.not_high:
	rts
check_period:
	cmp.w	#113,mc_period(a5)
	bge.s	.not_high
	move.w	#113,mc_period(a5)
.not_high:
	cmp.w	#856,mc_period(a5)
	ble.s	.not_low
	move.w	#856,mc_period(a5)
.not_low:
	rts

; what an effect does in the ticks after its row. a5 = MUSIC_CHANNEL. Changes d0-d2
go_on:
	moveq	#0,d0
	move.b	mc_effect(a5),d0
	moveq	#0,d1
	move.b	mc_param(a5),d1
	cmp.b	#$a,d0
	beq.s	.volume
	cmp.b	#1,d0
	beq.s	.up
	cmp.b	#2,d0
	beq.s	.down
	cmp.b	#3,d0
	beq.s	.to_note
	cmp.b	#4,d0
	beq.s	.vibrato
	cmp.b	#5,d0
	beq.s	.to_note_and_volume
	cmp.b	#6,d0
	beq.s	.vibrato_and_volume
	cmp.b	#$e9,d0
	beq.s	.again
	cmp.b	#$ec,d0
	beq.s	.cut
	rts
.up:
	neg.w	d1
.down:
	add.w	d1,mc_period(a5)
	bra.s	check_period
.to_note_and_volume:
	bsr.s	.volume
.to_note:
	move.w	mc_slides(a5),d1
	move.w	mc_target(a5),d2
	beq.s	.there
	move.w	mc_period(a5),d0
	cmp.w	d2,d0
	beq.s	.there
	blt.s	.lower
	sub.w	d1,d0
	cmp.w	d2,d0
	bge.s	.not_past
	bra.s	.past
.lower:
	add.w	d1,d0
	cmp.w	d2,d0
	ble.s	.not_past
.past:
	move.w	d2,d0
.not_past:
	move.w	d0,mc_period(a5)
.there:
	rts
.vibrato_and_volume:
	bsr.s	.volume
.vibrato:
	moveq	#0,d0
	move.b	mc_vibrato(a5),d0
	add.w	d0,mc_wave(a5)
	rts
.volume:
	move.w	d1,d2
	lsr.w	#4,d2
	bne.s	.louder
	and.w	#15,d1
	neg.w	d1
	move.w	d1,d2
.louder:
	add.w	d2,mc_volume(a5)
	bra	check_volume
.again:
	bsr.s	.ticks
	and.l	#$ffff,d0
	tst.w	d1
	beq.s	.there
	divu	d1,d0
	swap	d0
	tst.w	d0
	bne.s	.there
	st	mc_begins(a5)
	rts
.cut:
	bsr.s	.ticks
	cmp.w	d1,d0
	bne.s	.there
	clr.w	mc_volume(a5)
	rts
.ticks:						; d0 = ticks since the row
	move.w	music_speed,d0
	sub.w	music_wait,d0
	rts

; the period with arpeggio and vibrato. in: d0.w = period, a5 = MUSIC_CHANNEL. out: d0.w. Changes d1-d2/a0
played_period:
	move.b	mc_effect(a5),d1
	beq.s	.arpeggio
	cmp.b	#4,d1
	beq.s	.vibrato
	cmp.b	#6,d1
	beq.s	.vibrato
	rts
.arpeggio:
	moveq	#0,d1
	move.b	mc_param(a5),d1
	beq.s	.done
	moveq	#0,d2				; which of the three notes
	move.w	music_speed,d2
	sub.w	music_wait,d2
	divu	#3,d2
	swap	d2
	tst.w	d2
	beq.s	.done
	subq.w	#1,d2
	bne.s	.third
	lsr.w	#4,d1
.third:
	and.w	#15,d1
	add.w	d1,d1
	lea	semitones(pc),a0
	mulu	(a0,d1.w),d0
	swap	d0
.done:
	rts
.vibrato:
	move.w	mc_wave(a5),d1
	moveq	#31,d2
	and.w	d1,d2
	lea	sine(pc),a0
	move.b	(a0,d2.w),d2
	and.w	#$ff,d2
	moveq	#0,d3
	move.b	mc_vibrato+1(a5),d3
	mulu	d3,d2
	lsr.w	#7,d2
	btst	#5,d1
	beq.s	.down
	neg.w	d2
.down:
	add.w	d2,d0
	rts

semitones:	dc.w	65535,61858,58386,55109,52016,49097,46341,43740,41285,38968,36781,34716,32768,30929,29193,27554
sine:		dc.b	0,24,49,74,97,120,141,161,180,197,212,224,235,244,250,253,255,253,250,244,235,224,212,197,180,161,141,120,97,74,49,24
music_channels:	ds.b	MUSIC_CHANNEL*2
music_row:	dc.l	0				; the next
music_rows:	dc.w	0				; how many of the pattern have been played
music_position:	dc.w	0
music_jump:	dc.w	-1				; to this position after the row, or -1
music_speed:	dc.w	6				; ticks for each row
music_wait:	dc.w	1				; ticks until the next
music_volume:	dc.w	MUSIC_FULL			; of the whole. Up to MUSIC_FULL
music_on:	dc.b	0
	even
