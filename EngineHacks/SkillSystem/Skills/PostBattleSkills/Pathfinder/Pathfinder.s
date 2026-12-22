.thumb
.align

@ Pathfinder: a player unit may move its leftover squares after acting when an
@ ally within 3 tiles has this skill. Same rules as Canto+ (cantoplus.s).
@ Post-combat loop: r0 = acting unit. r6 = gActionData.

.equ PathfinderID, SkillTester+4
.equ GetUnit, 0x08018D0D
.equ GetUnitMov, 0x08018B45
.equ CheckEventFlag, 0x080798F9
.equ UpdateMapAndVision, 0x08019869
.equ gActionData, 0x0203A85C

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

push {r4-r7, lr}
mov r4, r0
ldr r6, =gActionData
ldrb r0, [r4, #0x0B]
cmp r0, #0x40
bhs End                     @ player units only
ldrb r0, [r4, #0x13]
cmp r0, #0
beq End
ldrb r0, [r6, #0x11]        @ action
cmp r0, #0x1E               @ found an enemy in the fog
beq End
cmp r0, #1                  @ none or wait
ble End
ldrb r0, [r6, #0x0C]
ldrb r1, [r4, #0x0B]
cmp r0, r1
bne End
ldr r0, [r4, #0x0C]
ldr r1, =0x00008840         @ canto pending, has moved, in ballista
tst r0, r1
bne End
mov r0, r4
blh GetUnitMov
ldrb r1, [r6, #0x10]        @ squares moved
cmp r0, r1
beq End
mov r0, #3
blh CheckEventFlag
cmp r0, #1
beq End

mov r5, #1                  @ deployment ID
Next:
mov r0, r5
blh GetUnit
mov r7, r0
cmp r7, #0
beq Skip
cmp r7, r4
beq Skip
ldr r0, [r7]
cmp r0, #0
beq Skip
ldr r0, [r7, #0x0C]
mov r1, #0x2C               @ dead, not deployed, rescued
tst r0, r1
bne Skip
ldrb r0, [r7, #0x10]
ldrb r1, [r4, #0x10]
sub r0, r0, r1
bpl DX
neg r0, r0
DX:
ldrb r1, [r7, #0x11]
ldrb r2, [r4, #0x11]
sub r1, r1, r2
bpl DY
neg r1, r1
DY:
add r0, r0, r1
cmp r0, #3
bgt Skip
mov r0, r7
ldr r1, PathfinderID
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
bne Grant
Skip:
add r5, #1
cmp r5, #0x40
blt Next
b End

Grant:
blh UpdateMapAndVision
ldr r0, [r4, #0x0C]
mov r1, #0x80
lsl r1, #8                  @ canto pending, read by TryMakeCantoUnit
orr r0, r1
str r0, [r4, #0x0C]
End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD PathfinderID
