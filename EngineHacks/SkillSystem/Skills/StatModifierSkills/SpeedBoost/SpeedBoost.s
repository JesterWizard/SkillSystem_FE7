.thumb
.align

@ SpeedBoost: +1 Move per turn after the first, up to +6.
@ Stat modifier: r0 = Move so far, r1 = unit. Returns the new Move in r0.

.equ SpeedBoostID, SkillTester+4
.equ gPlaySt, 0x0202BBF8

push {r4-r5, lr}
mov r4, r0
mov r5, r1

ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, SpeedBoostID
.short 0xf800
cmp r0, #0
beq End

ldr r0, =gPlaySt
ldrh r0, [r0, #0x10]        @ turn number
sub r0, r0, #1
ble End
cmp r0, #6
ble Add
mov r0, #6
Add:
add r4, r4, r0

End:
mov r0, r4
mov r1, r5
pop {r4-r5}
pop {r2}
bx r2

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD SpeedBoostID
