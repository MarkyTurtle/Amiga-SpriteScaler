; sound.s - the racer's own sounds, on the channels that the music (engine/src/music.s) leaves: 2 for the player's engine, 3 for everything
; else. Without music, 0 to 2 are free for the starting signal and the fanfare.
;
; Everything is a short wave that goes round and round, so a channel changes from one to another by itself when it next comes to the end,
; and is never turned off. Only the noise is long. What channel 3 has to say, the first of these that there is:
;	something that happens once: a crash, a bump, a checkpoint, a firework. fx_ in sounds.i, from make_sounds.py
;	the back tyre, when it smokes
;	the grass
;	the nearest rival's engine, louder the nearer it is, and lower when it has gone past
;	the crowd

NOISE_BYTES	equ	512
CROWD_PERIOD	equ	460
BRASS		equ	34				; volume, 0 to 64
FADES		equ	150				; how fast a note of the fanfare dies away, in 1/256 per fiftieth
RACE_MUSIC	equ	46				; its volume, MUSIC_FULL being 64
ENGINE_ON	equ	30				; the volumes of the engine: with the throttle open,
ENGINE_OFF	equ	21				; and closed,
ENGINE_IDLE	equ	17				; and standing still
RIVAL_HEARD	equ	900				; from this distance
RIVAL_LOUD	equ	30
SCREECH_LOUD	equ	30
GRASS_LOUD	equ	26

; waves: address, words
	rsreset
WAVE_BRASS	rs.b	8
WAVE_ENGINE	rs.b	8
WAVE_SCREECH	rs.b	8
WAVE_NOISE	rs.b	8

	rsreset
vo_volume	rs.w	1				; in 1/256
vo_fades	rs.w	1
VOICE		rs.b	0

; the first time: start the channels, without a sound. After that: silence. in: a6 = CUSTOM. Changes d0-d2/a0-a1
sound_reset:
	clr.l	music_at
	clr.w	crowd_noise
	clr.w	engine_volume
	clr.w	fx_rank
	clr.w	last_crash
	clr.w	last_bump
	lea	voices(pc),a0
	clr.l	(a0)+
	clr.l	(a0)+
	clr.l	(a0)
	tst.b	sound_on
	bne.s	.done
	st	sound_on
	lea	noise,a0
	move.w	#NOISE_BYTES/2-1,d1
	move.w	#$5a71,d0
.noise:
	mulu	#25173,d0
	add.w	#13849,d0
	move.w	d0,d2
	lsr.w	#5,d2
	eor.w	d0,d2
	move.w	d2,(a0)+
	dbra	d1,.noise
	lea	AUD0(a6),a1
	moveq	#4-1,d1
.channel:
	moveq	#WAVE_BRASS,d0
	bsr.s	set_wave
	move.w	#400,AUDPER(a1)
	clr.w	AUDVOL(a1)
	lea	$10(a1),a1
	dbra	d1,.channel
	move.w	#$00ff,ADKCON(a6)
	move.w	#$820f,DMACON(a6)
.done:
	rts

; what a channel plays once it is through with what it plays now. d0.w = WAVE_, a1 = channel. Changes d0/a0
set_wave:
	lea	waves(pc,d0.w),a0
	move.l	(a0)+,(a1)
	move.w	2(a0),AUDLEN(a1)
	rts
waves:
	dc.l	brass_wave,16/2
	dc.l	engine_wave,128/2
	dc.l	screech_wave,256/2
	dc.l	noise,NOISE_BYTES/2

; music from the beginning. d0.w = its volume. Changes d0/a0
play_music:
	btst	#0,sounds			; one of the options
	bne.s	.none
	move.w	d0,-(sp)
	bsr	music_start
	move.w	(sp)+,music_volume
.none:
	rts

; no music, so that channels 0 and 1 can have other sounds. Changes d0/a0-a1
end_music:
	bsr	music_stop
	lea	AUD0(a6),a1
	moveq	#WAVE_BRASS,d0
	bsr.s	set_wave
	lea	$10(a1),a1
	moveq	#WAVE_BRASS,d0
	bsr.s	set_wave
	move.w	#$8203,DMACON(a6)		; (one may have been off for a new note)
	rts

; one note, like brass. d0.w = channel, 0 to 2, d1.w = period, d2.w = volume, d3.w = how fast it dies away. a6 = CUSTOM. Changes d0/d2/a0-a1
sound_play:
	btst	#1,sounds
	bne.s	.quiet
	lea	voices(pc),a0
	lsl.w	#2,d0
	add.w	d0,a0
	lsl.w	#2,d0
	lea	AUD0(a6),a1
	add.w	d0,a1
	move.w	d1,AUDPER(a1)
	move.w	d2,AUDVOL(a1)
	lsl.w	#8,d2
	move.w	d2,vo_volume(a0)
	move.w	d3,vo_fades(a0)
.quiet:
	rts

; something that happens once, unless there is something more important now. a0 = fx_. Changes d0
fx_play:
	move.w	(a0)+,d0
	cmp.w	fx_rank(pc),d0
	blt.s	.not_now
	move.w	d0,fx_rank
	move.l	a0,fx_next
	move.w	#1,fx_wait
.not_now:
	rts

; in: d5.w = fiftieths since the last time, a6 = CUSTOM. Changes d0-d7/a0-a3
sound_update:
	tst.b	sound_on
	bne.s	.on
	bra	sound_reset			; the title, for the first time
.on:
	tst.w	phase
	bne.s	.no_title
	tst.b	music_on			; back at the title: the music is for the race
	beq.s	.no_title
	bsr	end_music
.no_title:
	cmp.w	#PHASE_FINISHED,phase		; after the finish it fades, and makes room for the fanfare
	blt.s	.music_done
	tst.b	music_on
	beq.s	.music_done
	sub.w	d5,music_volume
	bgt.s	.music_done
	clr.w	music_volume
	bsr	end_music
.music_done:
	btst	#1,sounds			; one of the options
	beq.s	.sounds
	clr.w	fx_rank
	clr.l	music_at
	clr.w	AUD0+$28(a6)
	clr.w	AUD0+$38(a6)
	tst.b	music_on
	bne.s	.quiet
	clr.w	AUD0+8(a6)
	clr.w	AUD0+$18(a6)
.quiet:
	rts
.sounds:
	tst.b	music_on
	bne.s	.no_notes
	bsr	notes
.no_notes:

; what has happened since the last time?
	move.w	crash,d0
	cmp.w	last_crash(pc),d0
	beq.s	.same_crash
	move.w	d0,last_crash
	beq.s	.same_crash
	cmp.w	#RECOVER,d0
	beq.s	.same_crash
	add.w	d0,d0
	lea	crash_sounds-2(pc),a0
	add.w	d0,a0
	add.w	(a0),a0
	bsr	fx_play
.same_crash:
	move.w	bump_time,d0
	move.w	last_bump(pc),d1
	move.w	d0,last_bump
	tst.w	d1
	bne.s	.same_bump
	tst.w	d0
	beq.s	.same_bump
	lea	fx_bump(pc),a0
	bsr	fx_play
.same_bump:
	move.w	stage,d0
	cmp.w	last_stage(pc),d0
	beq.s	.same_stage
	move.w	d0,last_stage
	beq.s	.same_stage
	lea	fx_checkpoint(pc),a0
	bsr	fx_play
.same_stage:
	move.w	phase,d0
	cmp.w	last_phase(pc),d0
	beq.s	.same_phase
	move.w	d0,last_phase
	cmp.w	#PHASE_LATE,d0
	bne.s	.same_phase
	lea	fx_late(pc),a0
	bsr	fx_play
.same_phase:
	bsr	engine_sound
	bra	other_sounds

; the notes of the fanfare, and the dying away of any. in: d5.w, a6 as above. Changes d0-d4/a0-a2
notes:
	move.l	music_at(pc),d0
	beq.s	.no_tune
	sub.w	d5,tune_wait
	bgt.s	.no_tune
	move.l	d0,a2
	moveq	#0,d4
.note:
	moveq	#0,d1
	move.b	(a2)+,d1
	beq.s	.same
	add.w	d1,d1
	lea	periods-2(pc),a0
	move.w	(a0,d1.w),d1
	move.w	d4,d0
	moveq	#BRASS,d2
	move.w	#FADES,d3
	bsr	sound_play
.same:
	addq.w	#1,d4
	cmp.w	#3,d4
	bne.s	.note
	moveq	#0,d0
	move.b	(a2)+,d0
	add.w	d0,tune_wait
	move.l	a2,music_at
	tst.b	3(a2)				; the end?
	bne.s	.no_tune
	clr.l	music_at
.no_tune:
	lea	voices(pc),a0
	lea	AUD0(a6),a1
	moveq	#3-1,d4
	cmp.w	#PHASE_CEREMONY,phase		; channel 2 is the engine's until then
	beq.s	.voice
	moveq	#2-1,d4
.voice:
	move.w	vo_fades(a0),d1
	mulu	d5,d1
	move.w	vo_volume(a0),d0
	sub.w	d1,d0
	bcc.s	.heard
	moveq	#0,d0
.heard:
	move.w	d0,vo_volume(a0)
	lsr.w	#8,d0
	move.w	d0,AUDVOL(a1)
	addq.l	#VOICE,a0
	lea	$10(a1),a1
	dbra	d4,.voice
	rts

; channel 2. in: d5.w, a6 as above. Changes d0-d3/a0-a1
engine_sound:
	lea	AUD0+$20(a6),a1
	move.w	phase,d0
	beq.s	.none
	cmp.w	#PHASE_CEREMONY,d0
	blt.s	.running
	cmp.w	#GETS_OFF,ceremony_time		; he turns it off
	blt.s	.running
	bne.s	.ceremony
.none:
	clr.w	engine_volume
	clr.w	AUDVOL(a1)
.ceremony:
	moveq	#WAVE_BRASS,d0
	bra	set_wave
.running:
	moveq	#WAVE_ENGINE,d0
	bsr	set_wave
	moveq	#ENGINE_IDLE,d2			; d2 = how loud it should be
	move.w	crash,d0
	beq.s	.riding
	cmp.w	#CRASH_LOW,d0
	beq.s	.how_fast
	cmp.w	#RECOVER,d0
	beq.s	.how_fast
	moveq	#0,d2				; the bike is on its side
	bra.s	.how_fast
.riding:
	tst.w	speed
	beq.s	.how_fast
	moveq	#ENGINE_OFF,d2
	tst.b	throttle
	beq.s	.how_fast
	moveq	#ENGINE_ON,d2
.how_fast:
	move.w	engine_volume(pc),d0		; it does not change all at once
	cmp.w	d2,d0
	beq.s	.volume_done
	blt.s	.louder
	subq.w	#1,d0
	bra.s	.volume_done
.louder:
	addq.w	#1,d0
.volume_done:
	move.w	d0,engine_volume
	move.w	d0,AUDVOL(a1)
	moveq	#0,d3				; between the periods for two speeds
	move.b	speed_part,d3
	move.w	speed,d0
	bsr.s	engine_period
	tst.b	throttle
	bne.s	.pulling
	move.w	d0,d1				; closed: a little lower
	lsr.w	#5,d1
	add.w	d1,d0
.pulling:
	eor.w	#1,engine_shake
	add.w	engine_shake(pc),d0
	move.w	d0,AUDPER(a1)
	move.w	d0,engine_now
	rts
; d0.w = speed, d3.w = the rest of it in 1/256. out: d0.w = period. Changes d1/a0
engine_period:
	add.w	d0,d0
	lea	engine_periods(pc),a0
	add.w	d0,a0
	move.w	(a0)+,d0
	move.w	(a0),d1
	sub.w	d0,d1
	muls	d3,d1
	asr.l	#8,d1
	add.w	d1,d0
	rts

; channel 3. in: d5.w, a6 as above. Changes d0-d7/a0-a3
other_sounds:
	lea	AUD0+$30(a6),a1
	tst.w	fx_rank
	beq	.nothing_happens
	sub.w	d5,fx_wait
	bgt.s	.same_part
	move.l	fx_next(pc),a2
	move.w	(a2)+,d0
	bmi.s	.over
	bsr	set_wave
	move.w	(a2)+,fx_period
	move.w	(a2)+,d0
	lsl.w	#8,d0
	move.w	d0,fx_volume
	move.w	(a2)+,fx_fades
	move.w	(a2)+,fx_wait
	move.w	(a2)+,fx_slides
	move.l	a2,fx_next
	bra.s	.play_it
.over:
	clr.w	fx_rank
	bra.s	.nothing_happens
.same_part:
	move.w	fx_slides(pc),d0
	muls	d5,d0
	add.w	d0,fx_period
	move.w	fx_fades(pc),d1
	mulu	d5,d1
	move.w	fx_volume(pc),d0
	sub.w	d1,d0
	bcc.s	.still_heard
	moveq	#0,d0
.still_heard:
	move.w	d0,fx_volume
.play_it:
	move.w	fx_period(pc),AUDPER(a1)
	move.w	fx_volume(pc),d0
	lsr.w	#8,d0
	move.w	d0,AUDVOL(a1)
	rts

.nothing_happens:
	move.w	phase,d0
	beq	.silence
	cmp.w	#PHASE_FINISHED,d0
	bge	.crowd
	tst.w	crash
	bne	.silence
	tst.b	skids
	beq.s	.no_skid
	moveq	#WAVE_SCREECH,d0
	bsr	set_wave
	add.w	#7,screech_shake		; never quite steady
	moveq	#15,d0
	and.w	screech_shake(pc),d0
	add.w	#330,d0
	sub.w	speed,d0			; and higher at speed
	move.w	d0,AUDPER(a1)
	move.w	#SCREECH_LOUD,AUDVOL(a1)
	rts
.no_skid:
	cmp.w	#4,speed
	blt.s	.no_grass
	move.w	road_x,d0
	bpl.s	.right
	neg.w	d0
.right:
	cmp.w	#ROAD_EDGE,d0
	ble.s	.no_grass
	moveq	#WAVE_NOISE,d0
	bsr	set_wave
	move.w	speed,d0			; the faster the higher
	mulu	#20,d0
	neg.w	d0
	add.w	#1500,d0
	move.w	d0,AUDPER(a1)
	move.w	#GRASS_LOUD,AUDVOL(a1)
	rts
.no_grass:
	cmp.w	#2,tunnel_on			; in a tunnel: the engine's sound again, a little later and not as loud
	bne.s	.no_echo
	moveq	#WAVE_ENGINE,d0
	bsr	set_wave
	lea	echo(pc),a0
	move.w	echo_at(pc),d0
	move.w	(a0,d0.w),d1
	move.w	engine_now(pc),(a0,d0.w)
	addq.w	#2,d0
	and.w	#ECHO*2-1,d0
	move.w	d0,echo_at
	move.w	d1,AUDPER(a1)
	move.w	engine_volume(pc),d0
	lsr.w	#1,d0
	move.w	d0,AUDVOL(a1)
	rts
.no_echo:
	move.w	#RIVAL_HEARD,d2			; d2 = how far the nearest rival is, a3 = which
	sub.l	a3,a3
	lea	rivals(pc),a2
	moveq	#RIVALS-1,d7
.rival:
	move.l	(a2),d0
	asr.l	#8,d0
	sub.w	#HIT_Z,d0
	bpl.s	.ahead
	neg.w	d0
.ahead:
	cmp.w	d2,d0
	bge.s	.further
	move.w	d0,d2
	move.l	a2,a3
.further:
	lea	RIVAL(a2),a2
	dbra	d7,.rival
	move.l	a3,d0
	beq.s	.silence
	moveq	#WAVE_ENGINE,d0
	bsr	set_wave
	move.w	#RIVAL_HEARD,d0
	sub.w	d2,d0
	mulu	#RIVAL_LOUD,d0
	divu	#RIVAL_HEARD,d0
	move.w	d0,AUDVOL(a1)
	move.w	rv_speed(a3),d0
	moveq	#0,d3
	move.b	d0,d3
	lsr.w	#8,d0
	cmp.w	#44,d0
	ble.s	.not_too_fast
	moveq	#44,d0
.not_too_fast:
	bsr	engine_period
	move.l	(a3),d1				; as it goes past, it gets lower: by up to 1/8 altogether
	asr.l	#8,d1
	sub.w	#HIT_Z,d1
	cmp.w	#128,d1
	ble.s	.not_far_ahead
	move.w	#128,d1
.not_far_ahead:
	cmp.w	#-128,d1
	bge.s	.not_far_behind
	move.w	#-128,d1
.not_far_behind:
	muls	d0,d1
	asr.l	#8,d1
	asr.l	#3,d1
	sub.w	d1,d0
	move.w	d0,AUDPER(a1)
	rts
.crowd:
	moveq	#WAVE_NOISE,d0
	bsr	set_wave
	move.w	#CROWD_PERIOD,AUDPER(a1)
	move.w	crowd_noise(pc),AUDVOL(a1)
	rts
.silence:
	clr.w	AUDVOL(a1)
	rts

voices:		ds.b	VOICE*3
music_at:	dc.l	0				; in fanfare, or 0
tune_wait:	dc.w	0
crowd_noise:	dc.w	0				; volume, or 0 for none
engine_volume:	dc.w	0
engine_shake:	dc.w	0
engine_now:	dc.w	400				; its period
ECHO		equ	8				; how many updates later its echo is. A power of 2
echo:		dcb.w	ECHO,400
echo_at:	dc.w	0
screech_shake:	dc.w	0
fx_rank:	dc.w	0				; 0: nothing happens
fx_next:	dc.l	0
fx_wait:	dc.w	0
fx_period:	dc.w	0
fx_volume:	dc.w	0				; in 1/256
fx_fades:	dc.w	0
fx_slides:	dc.w	0
last_crash:	dc.w	0				; what these were the last time
last_bump:	dc.w	0
last_stage:	dc.w	0
last_phase:	dc.w	0
sound_on:	dc.b	0
	even
crash_sounds:	dc.w	fx_crash_low-*,fx_crash_mid-*,fx_crash_high-*
	include	"sounds.i"
periods:						; from C, three octaves
	dc.w	1695,1600,1510,1425,1345,1270,1198,1131,1068,1008,951,898
	dc.w	847,800,755,713,673,635,599,566,534,504,476,449
	dc.w	424,400,377,356,336,317,300,283,267,252,238,224
	dc.w	212
; notes for three channels, 1 being the first of the periods and 0 for none, and how many fiftieths until the next
fanfare:
	dc.b	20,17,1,8
	dc.b	20,17,0,4
	dc.b	25,20,0,12
	dc.b	0,0,0,2
	dc.b	20,17,1,6
	dc.b	25,20,0,6
	dc.b	29,25,1,24
	dc.b	0,0,0,4
	dc.b	30,22,6,8
	dc.b	30,22,0,4
	dc.b	29,25,1,12
	dc.b	27,24,8,12
	dc.b	20,15,8,6
	dc.b	22,18,0,6
	dc.b	24,20,8,24
	dc.b	0,0,0,4
	dc.b	25,17,10,8
	dc.b	25,17,0,4
	dc.b	29,22,0,12
	dc.b	27,18,3,8
	dc.b	27,18,0,4
	dc.b	30,22,0,12
	dc.b	29,20,5,6
	dc.b	30,22,6,6
	dc.b	32,24,8,24
	dc.b	0,0,0,4
	dc.b	32,29,1,6
	dc.b	32,29,0,6
	dc.b	32,29,1,6
	dc.b	34,30,6,12
	dc.b	32,29,1,6
	dc.b	30,27,8,6
	dc.b	32,24,8,6
	dc.b	37,29,1,12
	dc.b	32,29,8,6
	dc.b	37,32,1,6
	dc.b	37,29,1,48
	dc.b	0,0,0,20
	dc.b	0,0,0,0
	even

	section	images,data_c
	include	"sounds_gfx.i"
	even
	section	copper,bss_c
noise:	ds.b	NOISE_BYTES
	section	program,code
