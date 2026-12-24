.thumb
.syntax unified

@ Pressing A on an enemy in the red range walks the unit to the end of the
@ movement arrow instead of buzzing.
@ Replaces 0x801CEF4, the "may the unit move here" check of the range view.
@ r0 = x, r1 = y. Returns 1 to move, 0 to refuse. The move itself follows the
@ arrow, so the destination is the arrow's end whatever tile the cursor is on.

.equ gMapUnit, 0x0202E3DC
.equ gMapMovement, 0x0202E3E4
.equ gMapRange, 0x0202E3E8
.equ gActiveUnit, 0x03004690
.equ gActiveUnitMoveOrigin, 0x0202BD48
.equ pArrow, 0x08B96444         @ -> arrow state (0x0203A878): +0x2C length, +0x2D x, +0x41 y
.equ GetTrapAt, 0x0802BA70
.equ AreUnitIdsAllied, 0x080238B0
.equ US_CANTO, 0x40
.equ US_BALLISTA, 0x800

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

@ r0 = tile value of map \map at (r4, r5)
.macro tile map
  ldr     r0, =\map
  ldr     r0, [r0]
  lsls    r1, r5, #2
  ldr     r0, [r0, r1]
  ldrb    r0, [r0, r4]
.endm

.global MoveCheck
.type MoveCheck, %function
MoveCheck:
    push    {r4, r5, r6, lr}
    adds    r4, r0, #0
    adds    r5, r1, #0
    tile    gMapUnit
    cmp     r0, #0
    bne     Occupied
    tile    gMapMovement
    cmp     r0, #0x77
    bhi     Refuse
    ldr     r0, =gActiveUnit    @ a ballista unit cannot stop on a ballista
    ldr     r0, [r0]
    ldr     r0, [r0, #0xC]
    ldr     r1, =US_BALLISTA
    tst     r0, r1
    beq     Allow
    ldr     r0, =gActiveUnitMoveOrigin
    movs    r1, #0
    ldrsh   r1, [r0, r1]
    cmp     r4, r1
    bne     Ballista
    movs    r1, #2
    ldrsh   r1, [r0, r1]
    cmp     r5, r1
    beq     Allow
Ballista:
    adds    r0, r4, #0
    adds    r1, r5, #0
    blh     GetTrapAt
    cmp     r0, #0
    beq     Allow
    ldrb    r0, [r0, #2]
    cmp     r0, #1
    beq     Refuse
    b       Allow

Occupied:
    adds    r6, r0, #0          @ who is there
    ldr     r0, =gActiveUnit
    ldr     r0, [r0]
    ldr     r1, [r0, #0xC]
    movs    r2, #US_CANTO       @ no attack after a canto move
    tst     r1, r2
    bne     Refuse
    ldrb    r0, [r0, #0xB]
    adds    r1, r6, #0
    blh     AreUnitIdsAllied
    lsls    r0, r0, #0x18
    bne     Refuse
    tile    gMapRange
    cmp     r0, #0
    beq     Refuse

    ldr     r0, =pArrow
    ldr     r0, [r0]
    adds    r0, #0x2C
    movs    r1, #0
    ldrsb   r1, [r0, r1]        @ arrow length
    cmp     r1, #0
    blt     Refuse
    adds    r1, r0, r1
    ldrb    r4, [r1, #1]        @ end x
    ldrb    r5, [r1, #0x15]     @ end y
    tile    gMapUnit            @ the arrow may end on an ally it passed
    cmp     r0, #0
    bne     Refuse
Allow:
    movs    r0, #1
    b       Return
Refuse:
    movs    r0, #0
Return:
    pop     {r4, r5, r6}
    pop     {r1}
    bx      r1

.align
.ltorg
