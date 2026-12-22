.thumb
.align

@ Plus / Minus: +4 to a stat while an ally with the partner skill is adjacent.
@ Stat modifier: r0 = stat so far, r1 = unit. Returns both.

.equ PlusID, SkillTester+4
.equ MinusID, SkillTester+8
.equ gMapSize, 0x0202E3D8
.equ gMapUnit, 0x0202E3DC
.equ GetUnit, 0x08018D0D

push {r4-r7, lr}
mov r4, r0
mov r5, r1
ldr r1, PlusID
ldr r2, MinusID
bl Check
ldr r1, MinusID
ldr r2, PlusID
bl Check
mov r0, r4
mov r1, r5
pop {r4-r7}
pop {r2}
bx r2

Check:                      @ r1 = own skill, r2 = partner skill
push {r2, r6, r7, lr}
mov r0, r5
bl HasSkill
cmp r0, #0
beq CheckDone
adr r6, Offsets
Next:
mov r0, #0
ldsb r0, [r6, r0]           @ dx
mov r1, #1
ldsb r1, [r6, r1]           @ dy
cmp r0, #0x7F
beq CheckDone
add r6, #2
ldrb r2, [r5, #0x10]
add r0, r0, r2              @ x
ldrb r2, [r5, #0x11]
add r1, r1, r2              @ y
ldr r3, =gMapSize
mov r2, #0
ldrsh r7, [r3, r2]
cmp r0, r7
bhs Next                    @ unsigned: also rejects -1
mov r2, #2
ldrsh r7, [r3, r2]
cmp r1, r7
bhs Next
ldr r3, =gMapUnit
ldr r3, [r3]
lsl r1, r1, #2
ldr r3, [r3, r1]
ldrb r0, [r3, r0]           @ deployment ID
cmp r0, #0
beq Next
ldrb r1, [r5, #0x0B]
cmp r0, r1
beq Next
eor r1, r0
mov r2, #0x80
tst r1, r2
bne Next                    @ other side
ldr r3, =GetUnit
mov lr, r3
.short 0xf800
cmp r0, #0
beq Next
ldr r1, [sp]                @ partner skill
bl HasSkill
cmp r0, #0
beq Next
add r4, #4
CheckDone:
pop {r2, r6, r7}
pop {r3}
bx r3

HasSkill:                   @ r0 = unit, r1 = skill ID -> r0
push {lr}
ldr r3, SkillTester
mov lr, r3
.short 0xf800
pop {r1}
bx r1

.align
Offsets:
.byte 0, -1, 0, 1, -1, 0, 1, 0, 0x7F, 0
.align
.ltorg

SkillTester:
@POIN SkillTester
@WORD PlusID
@WORD MinusID
