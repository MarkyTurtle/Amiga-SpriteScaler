; rotate.s - rotation about the line of sight.                               PLACEHOLDER: no code yet
;
; Positions are rotated exactly (a sine table and four multiplies). Images come from the cache at the nearest of 16
; angles. Round things such as rocks and bushes can use their upright image at any angle.
;
;	rotate_point	in: d0.w = x, d1.w = y, angle.  out: d0.w, d1.w
