.thumb
.syntax unified

@ Hold L as a battle starts to flip animations for that battle: off becomes on,
@ anything else becomes off.
@ Replaces GetBattleAnimKind (0x802A430). Returns 0 or 3 (on), 1 (off).

.equ gPlayStatus, 0x0202BBF8
.equ gBattleActor, 0x0203A3F0
.equ gBattleTarget, 0x0203A470
.equ pKeys, 0x08B857F8
.equ GetSoloAnimKind, 0x0802A40C

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global LToggleAnimKind
.type LToggleAnimKind, %function
LToggleAnimKind:
    push    {lr}
    ldr     r0, =gPlayStatus
    adds    r0, #0x42
    ldrb    r0, [r0]
    lsls    r0, r0, #0x1D
    lsrs    r0, r0, #0x1E
    cmp     r0, #2              @ per-unit setting
    bne     Toggle

    movs    r2, #0xC0
    ldr     r0, =gBattleActor
    ldrb    r1, [r0, #0xB]
    tst     r1, r2
    beq     Solo                @ a player attacks: their setting
    ldr     r0, =gBattleTarget
    ldrb    r1, [r0, #0xB]
    tst     r1, r2
    beq     Solo                @ a player is attacked: theirs
    movs    r0, #1
    b       Toggle
Solo:
    blh     GetSoloAnimKind

Toggle:
    ldr     r1, =pKeys
    ldr     r1, [r1]
    ldrh    r1, [r1, #4]        @ held keys
    lsrs    r1, r1, #10         @ L (0x200) into carry
    bcc     Done
    cmp     r0, #1
    beq     TurnOn
    movs    r0, #1
    b       Done
TurnOn:
    movs    r0, #0
Done:
    pop     {r1}
    bx      r1

.align
.ltorg
