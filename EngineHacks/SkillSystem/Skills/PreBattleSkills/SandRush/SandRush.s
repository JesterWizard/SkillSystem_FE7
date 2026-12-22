.thumb
.align

@ SandRush: Attack Speed is doubled in sandstorm.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ SandRushID, SkillTester+4
.equ gPlaySt, 0x0202BBF8

push {r4-r7, lr}
mov r4, r0

ldr r0, =gPlaySt
ldrb r0, [r0, #0x15]        @ weather
cmp r0, #6                   @ sandstorm
bne End
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, SandRushID
.short 0xf800
cmp r0, #0
beq End
mov r1, #0x5E               @ attack speed
ldrh r0, [r4, r1]
lsl r0, r0, #1
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD SandRushID
