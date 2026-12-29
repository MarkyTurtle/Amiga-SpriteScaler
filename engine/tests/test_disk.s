; test_disk.s - disk.s on its own at $10000, for test_disk.py
DISK_WRITES	equ	1
	org	$10000
	bra.w	disk_load			; +0
	bra.w	disk_service			; +4
	dc.l	disk_state,disk_done,boot_drive,DISK_BUFFER+DISK_WORDS*2	; +8
	bra.w	disk_save			; +24
	bra.w	disk_load_sector		; +28
	dc.l	disk_failed			; +32
	include	"hardware.i"
	include	"disk.s"
	include	"disk_write.s"
boot_drive:	dc.l	0
