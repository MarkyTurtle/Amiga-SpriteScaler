; scores.s - the five best scores: the table, entering a name, and keeping them on the disk, with the options (controls.s)
;
; The disk has them in the first sector of SCORE_TRACK. They are read once, and written after each new entry, or when the options have been changed, whenever the disk has nothing else to do; loading a stage waits for that.
; The track on the other side of the same cylinder, ID_TRACK, says that this is the game's disk, and is never written. It is looked at first, so that no other disk is ever spoiled.
; After writing, the sector is read back and compared. If the disk is protected or is another one, the scores last until the machine is turned off.
;
; What it looks like on the title is in panel.s.

SCORE_ROWS	equ	5
SCORE_TRACK	equ	29				; make_stages.py puts them there. Below 80: see disk_write.s
ID_TRACK	equ	28
SCORE_TRIES	equ	6				; to read a track: then something is wrong with it
SAVE_TRIES	equ	3
LETTER_WAIT	equ	18				; fiftieths until a letter goes on changing by itself,
LETTER_NEXT	equ	5				; and for each one from then on
ENTRY_TIME	equ	40*50				; for somebody who has gone away
VERDICT_TIME	equ	150				; how long it says whether the scores were saved

; one of the table: as on the disk
	rsreset
se_name		rs.b	4				; three letters, and 0
se_score	rs.l	1
SCORE_ENTRY	rs.b	0
OPTIONS		equ	8				; bytes
TABLE_LONGS	equ	(4+SCORE_ROWS*SCORE_ENTRY+OPTIONS)/4	; with score_mark

; a race is over: does its score go into the table? in: d2.l = score. Changes d0-d1/a0-a1
scores_add:
	move.w	#-1,entry_row
	lea	scores(pc),a0
	moveq	#0,d0
.look:
	cmp.l	se_score(a0),d2
	bgt	.here
	addq.l	#SCORE_ENTRY,a0
	addq.w	#1,d0
	cmp.w	#SCORE_ROWS,d0
	bne	.look
	rts
.here:
	move.w	d0,entry_row
	lea	scores_end-SCORE_ENTRY(pc),a1	; the others go down by one
.down:
	cmp.l	a0,a1
	beq	.in
	move.l	-(a1),SCORE_ENTRY(a1)
	move.l	-(a1),SCORE_ENTRY(a1)
	bra	.down
.in:
	move.l	last_name(pc),(a0)+
	move.l	d2,(a0)
	clr.w	entry_letter
	clr.w	entry_time
	clr.w	letter_time
	sf	entry_ready
	rts

; the joystick chooses letters. Call it instead of starting a race, while entry_row is not -1. in: d0.w = left, right, d1.w = up, down, d2.b = not 0 if fire has just been
; pressed. Changes d0-d3/a0
scores_enter:
	move.w	ticks,d3
	add.w	d3,entry_time
	cmp.w	#ENTRY_TIME,entry_time
	bge	.finished
	tst.b	entry_ready			; the race may have ended with the joystick held
	bne	.ready
	or.w	d0,d1
	bne	.done
	cmp.w	#25,entry_time
	blt	.done
	st	entry_ready
	rts
.ready:
	move.w	entry_row(pc),d3
	lsl.w	#3,d3				; (SCORE_ENTRY)
	add.w	entry_letter(pc),d3
	lea	scores(pc),a0
	add.w	d3,a0				; a0 = the letter
	tst.b	d2
	bne	.next
	tst.w	d0
	bne	.sideways
	tst.w	d1
	beq	.nothing
	move.w	ticks,d3
	sub.w	d3,letter_time
	bgt	.done
	moveq	#LETTER_WAIT,d3
	tst.b	letter_held
	beq	.first
	moveq	#LETTER_NEXT,d3
.first:
	move.w	d3,letter_time
	st	letter_held
	move.b	(a0),d3				; up: the next in the alphabet. A space is between Z and A
	cmp.b	#' ',d3
	bne	.letter
	moveq	#'A'-1,d3
.letter:
	sub.b	d1,d3
	cmp.b	#'A'-1,d3
	beq	.space
	bhi	.not_low
	moveq	#'Z',d3
.not_low:
	cmp.b	#'Z',d3
	bls	.known
.space:
	moveq	#' ',d3
.known:
	move.b	d3,(a0)
	rts
.sideways:
	tst.b	letter_held
	bne	.done
	st	letter_held
	add.w	entry_letter(pc),d0
	bmi	.done
	cmp.w	#3,d0
	bge	.done
	move.w	d0,entry_letter
	rts
.nothing:
	sf	letter_held
	clr.w	letter_time
.done:
	rts
.next:
	addq.w	#1,entry_letter
	cmp.w	#3,entry_letter
	blt	.done
.finished:
	move.w	entry_row(pc),d3
	lsl.w	#3,d3
	lea	scores(pc),a0
	move.l	(a0,d3.w),last_name
	move.w	#-1,entry_row
	st	save_wanted
	st	save_new
	move.w	#SAVE_TRIES,saves_left
	rts

; the options are closed: are they still what the disk has? Changes d1/a0
options_keep:
	lea	options(pc),a0
	move.l	(a0)+,d1
	cmp.l	options_kept(pc),d1
	bne	.changed
	move.l	(a0),d1
	cmp.l	options_kept+4(pc),d1
	beq	.same
.changed:
	move.l	options(pc),options_kept
	move.l	options+4(pc),options_kept+4
	or.b	#1,save_wanted			; (a new name has made it negative)
	st	save_new
	move.w	#SAVE_TRIES,saves_left
.same:
	rts

; --- the disk. Called by stages.s when it has nothing to load, or while this is at work. in: a6 = CUSTOM. Changes d0-d1/a0-a1
scores_disk:
	tst.w	disk_state			; still at it?
	beq	.ready
	tst.b	disk_writing
	bne	.done
	cmp.w	#SCORE_TRIES,disk_tries
	blt	.done
	move.w	#$4000,DSKLEN(a6)
	bsr	disk_stop
	move.w	scores_step(pc),d0		; it cannot be read. That may be so if the machine was turned off while it was written: then it is written again
	clr.w	scores_step
	cmp.w	#STEP_CHECK,d0
	beq	.again
	cmp.w	#STEP_ID,d0
	beq	.not_saved
	st	scores_read
	rts
.ready:
	move.w	scores_step(pc),d0
	move.w	.steps(pc,d0.w),d0
	jmp	.steps(pc,d0.w)
.steps:	dc.w	.idle-.steps,.were_read-.steps,.id-.steps,.written-.steps,.check-.steps
STEP_READ	equ	2
STEP_ID		equ	4
STEP_WRITE	equ	6
STEP_CHECK	equ	8

.idle:
	tst.b	scores_read
	bne	.save
	move.w	#SCORE_TRACK,d0
	moveq	#STEP_READ,d1
	bra	.read
.save:
	tst.b	save_wanted
	beq	.done
	moveq	#ID_TRACK,d0
	moveq	#STEP_ID,d1
.read:						; one sector of track d0. d1 = what comes next
	move.w	d1,scores_step
	lea	score_sector,a0
	bra	disk_load_sector
.were_read:
	st	scores_read
	clr.w	scores_step
	tst.b	save_wanted			; (somebody was very quick)
	bmi	.done
	tst.w	entry_row
	bpl	.done
	bsr	score_sum
	cmp.l	(a0),d0				; right?
	bne	.done
	lea	score_sector,a0
	move.l	(a0)+,d0
	cmp.l	score_mark(pc),d0
	bne	.done
	lea	scores(pc),a1
	moveq	#SCORE_ROWS*SCORE_ENTRY/4-1,d0
.take:
	move.l	(a0)+,(a1)+
	dbra	d0,.take
	move.l	(a0)+,d0
	move.l	(a0),d1
	move.l	d0,options_kept
	move.l	d1,options_kept+4
	tst.b	options_touched			; he knows better by now
	bne	.done
	move.l	d0,(a1)+			; (options)
	move.l	d1,(a1)
.done:
	rts
.id:
	lea	score_sector,a0
	lea	disk_id(pc),a1
	moveq	#DISK_ID/4-1,d0
.same_id:
	cmp.l	(a0)+,(a1)+
	bne	.not_saved
	dbra	d0,.same_id
	sf	save_new			; what changes from here on needs another time
	lea	score_sector,a0
	lea	score_mark(pc),a1
	moveq	#TABLE_LONGS-1,d0
.put:
	move.l	(a1)+,(a0)+
	dbra	d0,.put
	moveq	#(512-TABLE_LONGS*4)/4-1,d0
.empty:
	clr.l	(a0)+
	dbra	d0,.empty
	bsr	score_sum
	move.l	d0,(a0)
	move.l	d0,sum_written
	move.w	#STEP_WRITE,scores_step
	move.w	#SCORE_TRACK,d0
	lea	score_sector,a0
	bra	disk_save
.written:
	tst.b	disk_failed
	bne	.not_saved
	clr.l	score_sector+TABLE_LONGS*4
	move.w	#SCORE_TRACK,d0
	moveq	#STEP_CHECK,d1
	bra	.read
.check:
	bsr	score_sum
	cmp.l	(a0),d0
	bne	.again
	cmp.l	sum_written(pc),d0
	bne	.again
	move.b	#1,verdict
	bra	.over
.again:
	clr.w	scores_step
	subq.w	#1,saves_left
	bgt	.done
.not_saved:
	sf	save_new
	move.b	#-1,verdict
.over:
	clr.w	scores_step
	move.b	save_new(pc),save_wanted
	move.w	#VERDICT_TIME,verdict_time
	rts

; out: d0.l = sum of what is in score_sector, a0 = where it should be. Changes d1
score_sum:
	lea	score_sector,a0
	move.l	#$52454421,d0
	moveq	#TABLE_LONGS-1,d1
.long:
	rol.l	#1,d0
	add.l	(a0)+,d0
	dbra	d1,.long
	rts

disk_id:	dc.b	'INTO THE RED, SCORES IN TRACK 29'	; make_stages.py has the same
DISK_ID		equ	*-disk_id
score_mark:	dc.b	'RED3'
; until the disk has been read. In the same order as on it
scores:	dc.b	'TTE',0
	dc.l	140000
	dc.b	'TTE',0
	dc.l	110000
	dc.b	'TTE',0
	dc.l	80000
	dc.b	'TTE',0
	dc.l	50000
	dc.b	'TTE',0
	dc.l	25000
scores_end:
options:					; straight after the scores. The first six are in the order of the rows of the menu
use_mouse:	dc.b	0
buttons:	dc.b	0				; 0: fire is the throttle, 1: the brake, 2: the throttle is always open
cheat:		dc.b	0				; no time limit
sounds:		dc.b	0				; bit 0: no music, bit 1: no other sounds
rich:		dc.b	0				; 25 pictures a second, with more on them: rich.s
no_flashes:	dc.b	0				; of lightning
mouse_speed:	dc.b	1				; 0 to 2
	dc.b	0
	ifne	*-options-OPTIONS
	fail	"the options are not as long as OPTIONS says"
	endc
options_kept:	dc.b	0,0,0,0,0,0,1,0			; what the disk has, or will have soon
last_name:	dc.b	'AAA',0
sum_written:	dc.l	0
entry_row:	dc.w	-1				; whose name is being entered
entry_letter:	dc.w	0				; and which letter
entry_time:	dc.w	0
letter_time:	dc.w	0				; until it changes again
scores_step:	dc.w	0				; not 0: the disk is busy with this
saves_left:	dc.w	0
verdict_time:	dc.w	0
verdict:	dc.b	0				; 1: they are on the disk, -1: they are not
entry_ready:	dc.b	0
letter_held:	dc.b	0
scores_read:	dc.b	0
save_wanted:	dc.b	0
save_new:	dc.b	0				; has there been something new since the last time it was written?
	even
	section	sets,bss
score_sector:	ds.b	512
	section	program,code
;
