.thumb
.align

@ WonderGuard: Takes no damage from the same weapon type as its own.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ WonderGuardID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ ATTACK, 0x5A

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

@ the foe has the skill: zero our attack if the weapon types match
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, WonderGuardID
.short 0xf800
cmp r0, #0
beq End

mov r1, #0x50               @ weapon type
ldrb r0, [r4, r1]
ldrb r2, [r5, r1]
cmp r0, r2
bne End
mov r0, #0
mov r1, #ATTACK
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD WonderGuardID
