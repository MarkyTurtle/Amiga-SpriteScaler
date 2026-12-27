; test_disk.s - disk.s on its own at $10000, for test_disk.py
	org	$10000
	bra.w	disk_load			; +0
	bra.w	disk_service			; +4
	dc.l	disk_state,disk_done,boot_drive,DISK_BUFFER+DISK_WORDS*2	; +8
	include	"hardware.i"
	include	"disk.s"
boot_drive:	dc.l	0
