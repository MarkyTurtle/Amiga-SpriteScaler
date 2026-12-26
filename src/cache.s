; cache.s - making sizes at run time.                                        PLACEHOLDER: no code yet
;
; Every size is made on the PC today, which costs 120K of chip memory for three images. This module is for images
; or rotations that do not fit: a pool of chip memory, a small build budget per frame, and least-recently-used reuse.
;
;	cache_find	in: image, size, angle.  out: a ladder entry; the nearest one ready if that is not
;	cache_work	called once a frame: does at most one build step
;	scale_rows	drops lines by copying bands of rows (plain A to D blits)
;	scale_columns	drops columns by copying vertical strips (A constant as the edge mask, B image, C and D the target)
