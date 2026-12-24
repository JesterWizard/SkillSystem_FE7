.thumb
.syntax unified

@ Select on the map shows every enemy's attack range.
@ FE7 already has this map state (PlayerPhase proc label 0xC, shared with the
@ range view you get from pressing A on an enemy); nothing bound a button to it.
@ Hooked over the start of the Select check in PlayerPhase_IdleLoop (0x801C3CC).
@ r6 = PlayerPhase proc.

.equ Proc_Goto, 0x08004720
.equ HidePlayerInterface, 0x08085C7C
.equ ShowAllRanges, 0x0801C65C
.equ pKeys, 0x08B857F8
.equ gPlayStatus, 0x0202BBF8
.equ gBmStatus, 0x0202BBB8
.equ gMapUnit, 0x0202E3DC
.equ gActiveUnit, 0x03004690
.equ gActiveUnitMoveOrigin, 0x0202BD48
.equ Return_InfoToggle, 0x0801C3D5
.equ Return_NotSelect, 0x0801C43D
.equ Return_Done, 0x0801C499

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global DangerZoneSelect
.type DangerZoneSelect, %function
DangerZoneSelect:
    ldr     r1, =pKeys
    ldr     r2, [r1]
    ldrh    r3, [r2, #8]        @ newly pressed
    movs    r0, #4
    tst     r0, r3
    bne     Pressed
    ldr     r3, =Return_NotSelect
    bx      r3

Pressed:
    @ Lyn normal mode uses Select to switch the Info popups on and off.
    @ Keep that while the cursor is on a unit.
    ldr     r0, =gPlayStatus
    ldrb    r2, [r0, #0x1B]
    cmp     r2, #1
    bne     Show
    ldrb    r2, [r0, #0x14]
    movs    r0, #0x40           @ hard mode
    tst     r0, r2
    bne     Show
    ldr     r2, =gBmStatus
    movs    r0, #0x16
    ldrsh   r0, [r2, r0]        @ cursor y
    movs    r3, #0x14
    ldrsh   r3, [r2, r3]        @ cursor x
    ldr     r2, =gMapUnit
    ldr     r2, [r2]
    lsls    r0, r0, #2
    ldr     r0, [r2, r0]
    ldrb    r0, [r0, r3]
    cmp     r0, #0
    beq     Show
    ldr     r2, [r1]
    ldrh    r3, [r2, #8]
    movs    r0, #4
    ldr     r4, =Return_InfoToggle  @ r1 must stay &gKeys
    bx      r4

Show:
    movs    r1, #0
    ldr     r0, =gActiveUnit
    str     r1, [r0]            @ no single unit: the state shows all of them
    ldr     r0, =gBmStatus
    adds    r0, #0x3E
    strb    r1, [r0]            @ attack ranges, not staff ranges
    movs    r1, #0
    mvns    r1, r1
    ldr     r0, =gActiveUnitMoveOrigin
    str     r1, [r0]            @ no tile counts as the active unit's origin
    adds    r0, r6, #0
    movs    r1, #0xC
    blh     Proc_Goto
    ldr     r3, =Return_Done
    bx      r3

@ Proc call for label 0xC, in place of a bare call to 0x801C65C. The single
@ unit view (label 0xB) closes the map info windows first; without that, coming
@ back from the stat screen leaves its text drawn over the ranges.
.global DangerZoneShow
.type DangerZoneShow, %function
DangerZoneShow:
    push    {r4, lr}
    adds    r4, r0, #0
    blh     HidePlayerInterface
    adds    r0, r4, #0
    blh     ShowAllRanges
    pop     {r4}
    pop     {r0}
    bx      r0

.align
.ltorg
