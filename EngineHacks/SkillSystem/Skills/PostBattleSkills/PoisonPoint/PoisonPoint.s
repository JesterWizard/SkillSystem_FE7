.thumb
.align

@ PoisonPoint: after melee combat, the holder's foe is poisoned.
@ Post-combat loop: r0 = acting unit, r1 = its target or 0.

.equ PoisonPointID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ GetUnit, 0x08018D0D

push {r4-r5, lr}
cmp r1, #0
beq End
mov r4, r0                  @ actor unit
ldr r3, =GetUnit
ldrb r0, [r1, #0x0B]        @ the target's battle copy is already saved
mov lr, r3
.short 0xf800
mov r5, r0                  @ target unit
cmp r5, #0
beq End
ldr r3, =gBattleData
ldrb r0, [r3, #2]           @ range
cmp r0, #1
bne End
mov r0, r4
mov r1, r5
bl Poison
mov r0, r5
mov r1, r4
bl Poison
End:
pop {r4-r5}
pop {r0}
bx r0

Poison:                     @ r0 = holder, r1 = foe
push {r6, lr}
mov r6, r1
ldr r1, PoisonPointID
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
beq PoisonDone
ldrb r0, [r6, #0x13]
cmp r0, #0
beq PoisonDone              @ dead
mov r1, #0x30
ldrb r0, [r6, r1]
mov r2, #0x0F
and r0, r2
bne PoisonDone              @ already has a status
mov r0, #0x31               @ poison, 3 turns
strb r0, [r6, r1]
PoisonDone:
pop {r6}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD PoisonPointID
