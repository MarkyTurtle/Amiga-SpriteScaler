; made by games/racer/make_sounds.py: do not edit
; for each speed, the period of an engine
engine_periods:
	dc.w	1007,636,465,366,302,257,224,198,178,288,259,235
	dc.w	215,199,184,172,260,239,221,206,192,181,170,244
	dc.w	227,213,200,189,178,169,230,217,205,194,185,176
	dc.w	168,218,209,200,192,185,179,172,167,162
; sounds that happen once: how important, and then for each part the wave, period, volume, how fast that fades in 1/256, how long, and what is added to the period
fx_bump:	dc.w	3
	dc.w	24,300,44,900,10,12
	dc.w	-1
fx_splash:	dc.w	4
	dc.w	24,170,52,620,14,16
	dc.w	24,420,26,480,12,12
	dc.w	-1
fx_slide:	dc.w	4
	dc.w	16,290,40,260,30,3
	dc.w	-1
fx_crash_low:	dc.w	5
	dc.w	24,420,60,700,8,30
	dc.w	24,700,30,500,14,10
	dc.w	-1
fx_crash_mid:	dc.w	5
	dc.w	24,300,64,500,9,30
	dc.w	16,340,46,260,42,6
	dc.w	-1
fx_crash_high:	dc.w	5
	dc.w	24,260,64,200,12,30
	dc.w	24,620,40,330,26,4
	dc.w	24,420,60,600,16,25
	dc.w	24,700,34,400,22,8
	dc.w	-1
fx_checkpoint:	dc.w	4
	dc.w	0,283,44,300,5,0
	dc.w	0,212,44,300,5,0
	dc.w	0,336,44,300,5,0
	dc.w	0,212,48,420,28,0
	dc.w	-1
fx_late:	dc.w	4
	dc.w	0,566,44,250,9,0
	dc.w	0,673,44,250,9,0
	dc.w	0,847,44,250,9,0
	dc.w	0,1131,48,300,40,2
	dc.w	-1
fx_go:	dc.w	5
	dc.w	0,212,60,260,45,0
	dc.w	-1
fx_thunder:	dc.w	3
	dc.w	24,380,58,900,7,40
	dc.w	24,640,52,200,34,9
	dc.w	24,860,46,170,55,3
	dc.w	-1
fx_boom:	dc.w	2
	dc.w	24,700,50,420,30,14
	dc.w	-1
