.thumb
.align

@ Veteran: experience x1.5.
@ EXP loop: r0 = current EXP, r1 = this battle unit, r2 = the enemy. Returns EXP.

.equ VeteranID, SkillTester+4

push {r4, lr}
mov r4, r0
mov r0, r1
ldr r1, VeteranID
ldr r2, SkillTester
mov lr, r2
.short 0xf800
cmp r0, #0
beq End
mov r2, #3
mul r4, r2
lsr r4, r4, #1
End:
mov r0, r4
pop {r4}
pop {r1}
bx r1

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD VeteranID
