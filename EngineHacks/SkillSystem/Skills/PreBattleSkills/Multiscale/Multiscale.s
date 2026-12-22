.thumb
.align

@ Multiscale: Halves damage taken while at full HP.
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ MultiscaleID, SkillTester+4
.equ gBattleData, 0x0203A3D8

push {r4-r7, lr}
mov r4, r0
mov r5, r1

ldr r3, =gBattleData
ldrh r3, [r3]
mov r2, #3                  @ real or simulated battle
tst r3, r2
beq End

@ the foe has the skill: halve the damage we would deal
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, MultiscaleID
.short 0xf800
cmp r0, #0
beq End

ldrb r0, [r5, #0x12]        @ max HP
ldrb r1, [r5, #0x13]        @ current HP
cmp r1, r0
blt End
mov r1, #0x5A
ldrsh r2, [r4, r1]
mov r1, #0x5C
ldrsh r3, [r5, r1]
sub r0, r2, r3
ble End
lsr r0, r0, #1
sub r2, r2, r0
mov r1, #0x5A
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD MultiscaleID
