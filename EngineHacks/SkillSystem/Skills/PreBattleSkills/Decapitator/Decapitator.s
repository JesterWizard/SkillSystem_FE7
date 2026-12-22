.thumb
.align

@ Decapitator: Atk + foe's missing HP; Hit/Crit +80 if the foe is at half HP or less.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ DecapitatorID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ ATTACK, 0x5A
.equ HIT, 0x60
.equ CRIT, 0x66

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
ldr r1, DecapitatorID
.short 0xf800
cmp r0, #0
beq End

ldrb r0, [r5, #0x12]        @ foe max HP
ldrb r3, [r5, #0x13]        @ foe current HP
sub r0, r0, r3
mov r1, #ATTACK
ldrh r2, [r4, r1]
add r2, r0
strh r2, [r4, r1]
ldrb r0, [r5, #0x12]
lsr r0, r0, #1
cmp r3, r0
bgt End
mov r1, #HIT
ldrh r2, [r4, r1]
add r2, #80
strh r2, [r4, r1]
mov r1, #CRIT
ldrh r2, [r4, r1]
add r2, #80
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD DecapitatorID
