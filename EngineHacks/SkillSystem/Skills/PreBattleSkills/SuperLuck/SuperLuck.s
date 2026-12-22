.thumb
.align

@ SuperLuck: Luck is the unit's crit rate.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ SuperLuckID, SkillTester+4
.equ CRIT, 0x66

push {r4-r7, lr}
mov r4, r0
mov r5, r1

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, SuperLuckID
.short 0xf800
cmp r0, #0
beq End

ldrb r0, [r4, #0x19]        @ luck
mov r1, #CRIT
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD SuperLuckID
