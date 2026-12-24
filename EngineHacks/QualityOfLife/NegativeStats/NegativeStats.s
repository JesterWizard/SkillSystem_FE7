.thumb
.syntax unified

@ The weapon help box, with weight and crit shown as signed numbers.
@ Replaces 0x80828B0. r0 = item.

.equ Text, 0x0203E6B8
.equ GetWeaponRankString, 0x0801697C
.equ GetItemRangeString, 0x080168AC
.equ GetItemWeight, 0x08017310
.equ GetItemMight, 0x080172E0
.equ GetItemHit, 0x080172F8
.equ GetItemCrit, 0x08017328
.equ DrawString, 0x08005B18      @ text, x, color, string
.equ DrawNumber, 0x08005B3C      @ text, x (of the last digit), color, number
.equ WHITE, 7

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

@ draw what \get returns for the item (r5) at x on line r4
.macro draw get, call, x
  adds r0, r5, #0
  blh \get
  .ifc \call,DrawString
  adds r3, r0, #0
  adds r0, r4, #0
  movs r1, #\x
  movs r2, #WHITE
  blh DrawString, r6
  .else
  adds r1, r0, #0
  movs r2, #\x
  bl \call
  .endif
.endm

.global HelpBoxWeaponStats
.type HelpBoxWeaponStats, %function
HelpBoxWeaponStats:
    push    {r4, r5, r6, lr}
    adds    r5, r0, #0
    ldr     r4, =Text
    blh     GetWeaponRankString     @ r0 is still the item
    adds    r3, r0, #0
    adds    r0, r4, #0
    movs    r1, #0x20
    movs    r2, #WHITE
    blh     DrawString, r6
    draw    GetItemRangeString, DrawString, 0x44
    draw    GetItemWeight, Signed, 0x8C
    adds    r4, #8
    draw    GetItemMight, Unsigned, 0x20
    draw    GetItemHit, Unsigned, 0x50
    draw    GetItemCrit, Signed, 0x8C
    pop     {r4, r5, r6}
    pop     {r0}
    bx      r0

@ r1 = number, r2 = x, r4 = text
Unsigned:
    push    {lr}
    adds    r3, r1, #0
    adds    r0, r4, #0
    adds    r1, r2, #0
    movs    r2, #WHITE
    blh     DrawNumber, r6
    pop     {r0}
    bx      r0

Signed:
    push    {r5, r7, lr}
    adds    r5, r1, #0              @ number
    adds    r7, r2, #0              @ x
    cmp     r5, #0
    bge     Digits
    rsbs    r5, r5, #0
    adds    r1, r7, #0              @ the sign goes left of the digits
    subs    r1, #8
    cmp     r5, #10
    blt     Sign
    subs    r1, #8
    cmp     r5, #100
    blt     Sign
    subs    r1, #8
Sign:
    adds    r0, r4, #0
    movs    r2, #WHITE
    adr     r3, Minus
    blh     DrawString, r6
Digits:
    adds    r1, r5, #0
    adds    r2, r7, #0
    bl      Unsigned
    pop     {r5, r7}
    pop     {r0}
    bx      r0

@ The crit rate (0x8028D00): weapon crit + skill/2, floored at 0 because a
@ negative total prints as garbage. The class +15 of vanilla is left out, as
@ MasterSkillInstaller already removes it (the Crit Up skill replaces it).
@ r0 = battle unit.
.global CritRate
.type CritRate, %function
CritRate:
    push    {r4, lr}
    adds    r4, r0, #0
    adds    r0, #0x48
    ldrh    r0, [r0]                @ weapon
    blh     GetItemCrit
    movs    r1, #0x15
    ldrsb   r1, [r4, r1]            @ skill
    lsrs    r2, r1, #31
    adds    r1, r1, r2
    asrs    r1, r1, #1
    adds    r2, r1, r0
Floor:
    cmp     r2, #0
    bge     Store
    movs    r2, #0
Store:
    adds    r4, #0x66
    strh    r2, [r4]
    pop     {r4}
    pop     {r0}
    bx      r0

.align
Minus:
    .asciz "-"
.align
.ltorg
