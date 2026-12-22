.thumb
.align

@ NoGuard: Both sides always hit.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ NoGuardID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ HIT, 0x60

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

@ raise this unit's Hit if either side has the skill; the other side's pass
@ of the loop does the same for them
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, NoGuardID
.short 0xf800
cmp r0, #0
beq CheckFoe
b Apply
CheckFoe:
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, NoGuardID
.short 0xf800
cmp r0, #0
beq End
Apply:
mov r0, #255
mov r1, #HIT
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD NoGuardID
