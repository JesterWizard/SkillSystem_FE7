.thumb
.align

@ Pursuer: when initiating, AS +5 and attack + max HP / 4.
@ Its extra strike is in GetBattleUnitHitCount_Adept.
@ Pre-battle loop: r0 = battle unit.

.equ PursuerID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ gBattleActor, 0x0203A3F0

push {r4, lr}
mov r4, r0
ldr r0, =gBattleActor
cmp r0, r4
bne End
ldr r0, =gBattleData
ldrh r0, [r0]
mov r1, #3                  @ real or simulated battle
tst r0, r1
beq End
mov r0, r4
ldr r1, PursuerID
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
beq End
mov r1, #0x5E               @ attack speed
ldrh r0, [r4, r1]
add r0, #5
strh r0, [r4, r1]
mov r1, #0x5A               @ attack
ldrh r0, [r4, r1]
ldrb r2, [r4, #0x12]        @ max HP
lsr r2, r2, #2
add r0, r0, r2
strh r0, [r4, r1]
End:
pop {r4}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD PursuerID
