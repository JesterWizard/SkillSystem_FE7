.thumb
@ Awestruck, after combat: a player unit that attacked and ends next to a unit
@ with Attractive may act again. Once a turn: it shares Galeforce's state bit.
@ PostCombatSkills: r0 = active unit.
.equ AwestruckID, SkillTester+4
.equ AttractiveID, AwestruckID+4
.equ GetUnit,      0x08018D0C
.equ gUnitMap,     0x0202E3DC
.equ gMapSize,     0x0202E3D8      @ halfwords: width, height
.equ gActionData,  0x0203A85C
.equ GALEFORCE_USED, 0x400

.global AwestruckMove
.type AwestruckMove, %function
AwestruckMove:
push {r4-r7, lr}
mov r4, r0
ldrb r0, [r4, #0x13]
cmp r0, #0
beq Done                    @ fell in the fight
mov r1, #0xC0
ldrb r0, [r4, #0x0B]
tst r0, r1
bne Done                    @ the AI cannot take a second action
ldr r2, =gActionData
ldrb r0, [r2, #0x11]
cmp r0, #2                  @ attacked
bne Done
ldrb r0, [r2, #0x0C]
ldrb r1, [r4, #0x0B]
cmp r0, r1
bne Done
ldr r0, [r4, #0x0C]
ldr r1, =GALEFORCE_USED
tst r0, r1
bne Done
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, AwestruckID
.short 0xf800
cmp r0, #0
beq Done

mov r6, #0                  @ neighbour number
adr r7, Offsets
Neighbour:
lsl r0, r6, #1
add r0, r7
mov r1, #0
ldrsb r1, [r0, r1]          @ dx
mov r2, #1
ldrsb r2, [r0, r2]          @ dy
mov r0, #0x10
ldrsb r0, [r4, r0]
add r1, r0                  @ x
mov r0, #0x11
ldrsb r0, [r4, r0]
add r2, r0                  @ y
ldr r3, =gMapSize
mov r0, #0
ldrsh r0, [r3, r0]
cmp r1, r0
bhs Next                    @ unsigned: also rejects -1
mov r0, #2
ldrsh r0, [r3, r0]
cmp r2, r0
bhs Next
ldr r0, =gUnitMap
ldr r0, [r0]
lsl r2, r2, #2
ldr r0, [r0, r2]
ldrb r0, [r0, r1]
cmp r0, #0
beq Next
ldr r3, =GetUnit
mov lr, r3
.short 0xf800
mov r5, r0
ldr r1, [r5]
cmp r1, #0
beq Next
ldrb r1, [r5, #0x13]
cmp r1, #0
beq Next                    @ just defeated, not yet cleared
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, AttractiveID
.short 0xf800
cmp r0, #0
bne Act
Next:
add r6, #1
cmp r6, #4
blt Neighbour
b Done

Act:
ldr r0, [r4, #0x0C]
mov r1, #0x42               @ turn ended, cantoing
bic r0, r1
ldr r1, =GALEFORCE_USED
orr r0, r1
str r0, [r4, #0x0C]

Done:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align
Offsets:
.byte -1, 0,  1, 0,  0, -1,  0, 1
.align
SkillTester:
@POIN SkillTester
@WORD AwestruckID
@WORD AttractiveID
