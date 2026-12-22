.thumb
.align

@ StoneBody: Less physical damage taken, by how much the unit's Con beats the foe's.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ StoneBodyID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ DEFENSE, 0x5C
.equ MAGIC_WEAPON, 0x42

push {r4-r7, lr}
mov r4, r0
mov r5, r1

@ no live opponent on the stat screen
ldr r3, =gBattleData
ldrb r3, [r3]
cmp r3, #4
beq End
ldr r3, [r5, #4]
cmp r3, #0
beq End

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, StoneBodyID
.short 0xf800
cmp r0, #0
beq End

ldr r0, [r5, #0x4C]         @ foe weapon attributes
mov r1, #MAGIC_WEAPON
tst r0, r1
bne End
mov r1, #0x1A               @ total Con in a battle unit
ldrsb r0, [r4, r1]
ldrsb r2, [r5, r1]
sub r0, r0, r2
ble End
mov r1, #DEFENSE
ldrh r2, [r4, r1]
add r2, r0
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD StoneBodyID
