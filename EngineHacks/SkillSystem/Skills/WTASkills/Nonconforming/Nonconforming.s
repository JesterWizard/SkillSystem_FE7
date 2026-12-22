.thumb
.align

@ Nonconforming: the weapon triangle is inverted when either side has it.
@ WTA loop: r0 = attacker battle unit, r1 = defender.

.equ NonconformingID, SkillTester+4

push {r4-r6, lr}
mov r4, r0
mov r5, r1

ldr r3, SkillTester
mov lr, r3
mov r0, r4
ldr r1, NonconformingID
.short 0xf800
cmp r0, #0
bne Invert
ldr r3, SkillTester
mov lr, r3
mov r0, r5
ldr r1, NonconformingID
.short 0xf800
cmp r0, #0
beq End

Invert:
mov r6, r4
bl Negate
mov r6, r5
bl Negate

End:
pop {r4-r6}
pop {r0}
bx r0

Negate:                     @ negate the hit (0x53) and attack (0x54) bonuses
mov r0, #0x53
ldrb r1, [r6, r0]
neg r1, r1
strb r1, [r6, r0]
mov r0, #0x54
ldrb r1, [r6, r0]
neg r1, r1
strb r1, [r6, r0]
bx lr

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD NonconformingID
