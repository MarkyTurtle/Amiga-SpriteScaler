; sound.s - the few sounds there are: the starting lights, a crowd, fireworks, and a fanfare
;
; All four channels play all the time, and only their pitch and volume change, so nothing has to wait for the sound hardware. 0 to 2 have the same short
; wave, bright like brass, and 3 has noise. A note dies away by itself; the crowd is what is heard of the noise between bangs.

AUD0LCH		equ	$0a0				; the others are $10 apart
AUDLEN		equ	$4
AUDPER		equ	$6
AUDVOL		equ	$8
WAVE_BYTES	equ	16
NOISE_BYTES	equ	512
CROWD_PERIOD	equ	460
BRASS		equ	34				; volume, 0 to 64
FADES		equ	150				; how fast a note of the fanfare dies away, in 1/256 per fiftieth

	rsreset
vo_volume	rs.w	1				; in 1/256
vo_fades	rs.w	1
VOICE		rs.b	0

; start all four, without a sound. in: a6 = CUSTOM. Changes d0-d2/a0-a1
sound_reset:
	clr.l	music_at
	clr.w	crowd_noise
	lea	voices(pc),a0
	clr.l	(a0)+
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
	lea	AUD0LCH(a6),a0
	moveq	#4-1,d1
.channel:
	move.l	#brass_wave,(a0)
	move.w	#WAVE_BYTES/2,AUDLEN(a0)
	move.w	#400,AUDPER(a0)
	clr.w	AUDVOL(a0)
	lea	$10(a0),a0
	dbra	d1,.channel
	move.l	#noise,-$10(a0)
	move.w	#NOISE_BYTES/2,AUDLEN-$10(a0)
	move.w	#$00ff,ADKCON(a6)
	move.w	#$820f,DMACON(a6)
.done:
	rts

; d0.w = channel, d1.w = period, d2.w = volume, d3.w = how fast it dies away. a6 = CUSTOM. Changes d0/d2/a0-a1
sound_play:
	lea	voices(pc),a0
	lsl.w	#2,d0
	add.w	d0,a0
	lsl.w	#2,d0
	lea	AUD0LCH(a6),a1
	add.w	d0,a1
	move.w	d1,AUDPER(a1)
	move.w	d2,AUDVOL(a1)
	lsl.w	#8,d2
	move.w	d2,vo_volume(a0)
	move.w	d3,vo_fades(a0)
	rts

; in: d5.w = fiftieths since the last time, a6 = CUSTOM. Changes d0-d4/a0-a2
sound_update:
	tst.b	sound_on
	beq	.done
	move.l	music_at,d0
	beq.s	.no_music
	sub.w	d5,music_wait
	bgt.s	.no_music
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
	bsr.s	sound_play
.same:
	addq.w	#1,d4
	cmp.w	#3,d4
	bne.s	.note
	moveq	#0,d0
	move.b	(a2)+,d0
	add.w	d0,music_wait
	move.l	a2,music_at
	tst.b	3(a2)				; the end?
	bne.s	.no_music
	clr.l	music_at
.no_music:
	lea	voices(pc),a0
	lea	AUD0LCH(a6),a1
	moveq	#4-1,d4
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
	tst.w	d4
	bne.s	.volume
	cmp.w	crowd_noise,d0
	bge.s	.volume
	move.w	crowd_noise,d0
	move.w	#CROWD_PERIOD,AUDPER(a1)
.volume:
	move.w	d0,AUDVOL(a1)
	addq.l	#VOICE,a0
	lea	$10(a1),a1
	dbra	d4,.voice
.done:
	rts

voices:		ds.b	VOICE*4
music_at:	dc.l	0				; in fanfare, or 0
music_wait:	dc.w	0
crowd_noise:	dc.w	0				; volume, or 0 for none
sound_on:	dc.b	0
	even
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
brass_wave:	dc.b	94,120,47,47,28,20,15,-3,3,-15,-20,-28,-47,-47,-120,-94
	even
	section	copper,bss_c
noise:	ds.b	NOISE_BYTES
	section	program,code
