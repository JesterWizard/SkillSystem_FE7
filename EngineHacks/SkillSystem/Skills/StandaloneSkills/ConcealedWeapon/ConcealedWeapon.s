.thumb
.align

@ ConcealedWeapon: fight in the arena with the unit's own equipped weapon.
@ Hooked at 0x802ED88 in FE7's arena weapon setup: r0 = address of the arena
@ weapon's item ID, r4 = gArenaState. Returns to 0x802ED90.

.equ ConcealedWeaponID, SkillTester+4
.equ MakeNewItem, 0x08016175
.equ GetUnitEquippedWeapon, 0x08016765
.equ gActiveUnit, 0x03004690
.equ ReturnAddr, 0x0802ED91

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

ldrb r0, [r0]
blh MakeNewItem
strh r0, [r4, #0x1A]        @ vanilla arena weapon
ldr r0, =gActiveUnit
ldr r0, [r0]
ldr r1, ConcealedWeaponID
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
beq End
ldr r0, =gActiveUnit
ldr r0, [r0]
blh GetUnitEquippedWeapon
cmp r0, #0
beq End
strh r0, [r4, #0x1A]
End:
ldr r3, =ReturnAddr
bx r3

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD ConcealedWeaponID
