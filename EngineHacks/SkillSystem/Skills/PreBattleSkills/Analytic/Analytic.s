.thumb
.align

@ Analytic: +5 damage if slower than the foe, +10 if slower by 4 or more.
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ AnalyticID, SkillTester+4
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
ldr r1, AnalyticID
.short 0xf800
cmp r0, #0
beq End

mov r1, #0x5E               @ attack speed
ldrsh r2, [r4, r1]
ldrsh r3, [r5, r1]
sub r3, r3, r2              @ how much faster the foe is
ble End
mov r2, #5
cmp r3, #4
blt Apply
mov r2, #10
Apply:
mov r1, #0x5A               @ attack
ldrh r3, [r4, r1]
add r3, r3, r2
strh r3, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD AnalyticID
