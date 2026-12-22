.thumb
.align

@ LunarBrace: When initiating, ignores 25% of the foe's Def/Res.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ LunarBraceID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ gBattleTarget, 0x0203A470
.equ DEFENSE, 0x5C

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

@ we are the target and the initiator has the skill
ldr r0, =gBattleTarget
cmp r4, r0
bne End
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, LunarBraceID
.short 0xf800
cmp r0, #0
beq End

mov r1, #DEFENSE
ldrh r0, [r4, r1]
mov r2, #3
mul r0, r2
lsr r0, r0, #2
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD LunarBraceID
