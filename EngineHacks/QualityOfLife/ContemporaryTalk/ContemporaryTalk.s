.thumb
.syntax unified

@ Talk and Support do not end the unit's turn: the unit menu opens again where
@ the unit stands, the way it does after a trade.
@ Replaces the player phase's "after the action" call (0x801CC90). r0 = proc.

.equ gActiveUnit, 0x03004690
.equ gActionData, 0x0203A85C     @ +0x11 action
.equ gBmStatus, 0x0202BBB8       @ +0x3D actions taken without ending the turn
.equ AfterAction, 0x0801CC90
.equ RefreshEntityMaps, 0x08019ABC
.equ RenderMap, 0x08019504
.equ RefreshUnitSprites, 0x08025724
.equ HideUnitSprite, 0x08026574
.equ EndAllMus, 0x0806CCB8
.equ StartMu, 0x0806BAF0
.equ Proc_Goto, 0x08004720
.equ ACTION_TALK, 0x0C
.equ ACTION_SUPPORT, 0x0D
.equ TAKEN, 1                    @ the flag a trade sets: B now ends the turn
.equ US_HIDDEN_DONE, 3           @ hidden | has acted
.equ US_GONE, 0x0C               @ dead or off the map
.equ LABEL_UNIT_MENU, 2

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global AfterTalkOrSupport
.type AfterTalkOrSupport, %function
AfterTalkOrSupport:
    push    {r4, r5, r6, lr}
    adds    r5, r0, #0
    ldr     r6, =gActionData
    ldrb    r0, [r6, #0x11]
    cmp     r0, #ACTION_TALK
    beq     Check
    cmp     r0, #ACTION_SUPPORT
    bne     Vanilla
Check:
    ldr     r4, =gActiveUnit
    ldr     r4, [r4]
    ldrb    r1, [r4, #0xB]
    movs    r0, #0xC0            @ player units only
    tst     r1, r0
    bne     Vanilla
    ldr     r1, [r4, #0xC]
    movs    r0, #US_GONE
    tst     r1, r0
    bne     Vanilla

    movs    r0, #0
    strb    r0, [r6, #0x11]
    ldr     r2, =gBmStatus + 0x3D
    ldrb    r0, [r2]
    movs    r1, #TAKEN
    orrs    r0, r1
    strb    r0, [r2]
    ldr     r0, [r4, #0xC]
    movs    r1, #US_HIDDEN_DONE
    bics    r0, r1
    str     r0, [r4, #0xC]
    blh     RefreshEntityMaps
    blh     RenderMap
    blh     RefreshUnitSprites
    adds    r0, r4, #0
    blh     HideUnitSprite
    blh     EndAllMus
    adds    r0, r4, #0
    blh     StartMu
    adds    r0, r5, #0
    movs    r1, #LABEL_UNIT_MENU
    blh     Proc_Goto
    b       End
Vanilla:
    adds    r0, r5, #0
    blh     AfterAction
End:
    pop     {r4, r5, r6}
    pop     {r0}
    bx      r0

.align
.ltorg
