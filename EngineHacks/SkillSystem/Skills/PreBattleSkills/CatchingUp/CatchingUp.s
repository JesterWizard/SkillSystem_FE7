.thumb
.align

@ CatchingUp: Damage + the foe's speed lead beyond the doubling threshold.
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ CatchingUpID, SkillTester+4
.equ gBattleData, 0x0203A3D8

push {r4-r7, lr}
mov r4, r0
mov r5, r1

ldr r3, =gBattleData
ldrh r3, [r3]
mov r2, #3                  @ real or simulated battle
tst r3, r2
beq End

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, CatchingUpID
.short 0xf800
cmp r0, #0
beq End

mov r1, #0x5E
ldrsh r2, [r4, r1]
ldrsh r3, [r5, r1]
sub r3, r3, r2
sub r3, #4
ble End
mov r1, #0x5A
ldrh r2, [r4, r1]
add r2, r2, r3
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD CatchingUpID
