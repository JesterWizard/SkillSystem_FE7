.thumb
.align

@ SnowWarning, Sandstream, Drizzle, Drought, Airlock: on turn 1, a holder on
@ either side sets the weather. Later table entries win, so Airlock beats all.
@ Silent turn-loop function: no arguments, returns 0.

.equ SkillTester, WeatherSkillTable+4
.equ gPlaySt, 0x0202BBF8
.equ GetUnit, 0x08018D0D

push {r4-r7, lr}
ldr r0, =gPlaySt
ldrh r0, [r0, #0x10]        @ turn number
cmp r0, #1
bne End

ldr r4, WeatherSkillTable   @ {skill ID, weather} byte pairs, ID 0 ends
NextSkill:
ldrb r5, [r4]
cmp r5, #0
beq End
mov r6, #1                  @ deployment ID
UnitLoop:
ldr r3, =GetUnit
mov lr, r3
mov r0, r6
.short 0xf800
mov r7, r0
cmp r7, #0
beq NextUnit
ldr r0, [r7]
cmp r0, #0
beq NextUnit
ldr r0, [r7, #0x0C]         @ state
mov r1, #0x0C               @ dead | not deployed
tst r0, r1
bne NextUnit
ldr r3, SkillTester
mov lr, r3
mov r0, r7
mov r1, r5
.short 0xf800
cmp r0, #0
beq NextUnit
ldrb r0, [r4, #1]
ldr r1, =gPlaySt
strb r0, [r1, #0x15]        @ weather
b SkillDone
NextUnit:
add r6, #1
cmp r6, #0xC0
blt UnitLoop
SkillDone:
add r4, #2
b NextSkill

End:
mov r0, #0
pop {r4-r7}
pop {r1}
bx r1

.ltorg
.align

WeatherSkillTable:
@POIN WeatherSkillTable
@POIN SkillTester
