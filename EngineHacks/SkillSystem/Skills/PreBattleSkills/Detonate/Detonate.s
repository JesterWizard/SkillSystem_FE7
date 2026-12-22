.thumb
.align

@ Detonate: the menu attack swings with attack = weapon uses left, and the
@ weapon is left with one use so that a hit breaks it.
@ Pre-battle loop: r0 = battle unit.

.equ DetonateID, SkillTester+4
.equ AttackType, 0x0203F101
.equ gBattleData, 0x0203A3D8
.equ gBattleActor, 0x0203A3F0

push {r4, lr}
mov r4, r0
ldr r0, =AttackType
ldrb r0, [r0]
cmp r0, #17
bne End
ldr r0, =gBattleActor
cmp r0, r4
bne End
ldrb r0, [r4, #0x0B]
cmp r0, #0x40
bhs End                     @ a stale marker must not reach the AI
mov r0, r4
ldr r1, DetonateID
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
beq End
mov r1, #0x4A               @ weapon before battle: uses in the high byte
ldrh r0, [r4, r1]
lsr r0, r0, #8
cmp r0, #0xFF               @ unbreakable
beq End
mov r1, #0x5A
strh r0, [r4, r1]           @ attack
ldr r0, =gBattleData
ldrh r0, [r0]
mov r1, #1                  @ real battle
tst r0, r1
beq End
mov r1, #0x48
ldrb r0, [r4, r1]           @ item ID
mov r2, #1
lsl r2, r2, #8
orr r0, r2                  @ one use
strh r0, [r4, r1]
End:
pop {r4}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD DetonateID
