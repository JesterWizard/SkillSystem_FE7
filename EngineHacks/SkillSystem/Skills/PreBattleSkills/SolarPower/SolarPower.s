.thumb
.align

@ SolarPower: +25% Mag as damage with magic weapons in flames.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ SolarPowerID, SkillTester+4
.equ gPlaySt, 0x0202BBF8

push {r4-r7, lr}
mov r4, r0

ldr r0, =gPlaySt
ldrb r0, [r0, #0x15]        @ weather
cmp r0, #5                  @ flames
bne End
ldr r0, [r4, #0x4C]         @ weapon attributes
mov r1, #0x42               @ magic sword | magic
tst r0, r1
beq End
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, SolarPowerID
.short 0xf800
cmp r0, #0
beq End
mov r0, #0x47               @ Mag (StrMag split)
ldrsb r0, [r4, r0]
asr r0, r0, #2
mov r1, #0x5A               @ attack
ldrh r2, [r4, r1]
add r2, r2, r0
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD SolarPowerID
