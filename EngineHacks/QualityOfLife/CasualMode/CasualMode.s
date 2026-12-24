.thumb
.syntax unified

@ Casual mode: a fallen player unit retreats and returns next chapter.
@ CasualModeSetting (a word set by the .event): 0 off, 1 always on,
@ anything else is the event flag that turns it on.

.equ GetFlag, 0x080798F8
.equ GetUnit, 0x08018D0C
.equ ClearUnit, 0x08017508
.equ ClearUnitSupports, 0x08026844
.equ Cleanup_Resume, 0x0807A8DB

.equ US_HIDDEN, 1
.equ US_DEAD, 4
.equ US_NOT_DEPLOYED, 8

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

@ Replaces KillUnit (0x8017E90). r0 = unit.
.global CasualKillUnit
.type CasualKillUnit, %function
CasualKillUnit:
    push    {r4, lr}
    adds    r4, r0, #0
    ldrb    r1, [r4, #0xB]
    movs    r0, #0xC0
    tst     r0, r1
    beq     Player
    movs    r0, #0
    str     r0, [r4]            @ enemies and allies are removed, as before
    b       KillDone
Player:
    ldr     r0, =CasualModeSetting
    ldr     r0, [r0]
    cmp     r0, #0
    beq     Die
    cmp     r0, #1
    beq     Retreat
    blh     GetFlag
    cmp     r0, #0
    beq     Die
Retreat:
    ldr     r0, [r4, #0xC]
    movs    r1, #(US_HIDDEN | US_NOT_DEPLOYED)
    orrs    r0, r1
    str     r0, [r4, #0xC]      @ supports are kept
    b       KillDone
Die:
    ldr     r0, [r4, #0xC]
    movs    r1, #(US_HIDDEN | US_DEAD)
    orrs    r0, r1
    str     r0, [r4, #0xC]
    adds    r0, r4, #0
    blh     ClearUnitSupports
KillDone:
    pop     {r4}
    pop     {r0}
    bx      r0

@ Replaces the start of the chapter-end unit cleanup (0x807A8B8), shared by
@ every chapter transition. It runs before units are healed, so a retreated
@ unit is the one that is still at 0 HP, benched and not dead. A unit the
@ player benched has HP. Ends by rejoining the vanilla routine at its second
@ loop with the same stack it would have had.
.global CasualChapterCleanup
.type CasualChapterCleanup, %function
CasualChapterCleanup:
    push    {r4, r5, r6, lr}
    movs    r4, #1
ReviveLoop:
    adds    r0, r4, #0
    blh     GetUnit
    cmp     r0, #0
    beq     NextPlayer
    ldr     r1, [r0]
    cmp     r1, #0
    beq     NextPlayer
    movs    r1, #0x13
    ldrsb   r1, [r0, r1]        @ current HP
    cmp     r1, #0
    bne     NextPlayer
    ldr     r1, [r0, #0xC]
    movs    r2, #(US_DEAD | US_NOT_DEPLOYED)
    ands    r2, r1
    cmp     r2, #US_NOT_DEPLOYED
    bne     NextPlayer
    movs    r2, #US_NOT_DEPLOYED
    bics    r1, r2
    ldr     r2, =0x00200000     @ "was benched" carried to the next chapter
    bics    r1, r2
    str     r1, [r0, #0xC]
NextPlayer:
    adds    r4, #1
    cmp     r4, #0x3F
    ble     ReviveLoop

    movs    r4, #0x41           @ vanilla first loop: clear non-player units
ClearLoop:
    adds    r0, r4, #0
    blh     GetUnit
    cmp     r0, #0
    beq     NextOther
    ldr     r1, [r0]
    cmp     r1, #0
    beq     NextOther
    blh     ClearUnit
NextOther:
    adds    r4, #1
    cmp     r4, #0xBF
    ble     ClearLoop
    ldr     r3, =Cleanup_Resume
    bx      r3

.align
.ltorg
