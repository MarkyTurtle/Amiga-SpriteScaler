; compose.s - large things built from several cached images.                  PLACEHOLDER: no code yet
;
; A structure is a list of parts: image and offset from the structure's position. Offsets are worked out for every
; ladder step on the PC, so placing a part is an add. All parts use the same step, and overlap by a tenth so that
; rounding never opens a gap.
;
;	draw_structure	in: position, ladder step, part list. Calls cull_test and draw_image for each part
