.thumb
.align

@ Flank: +50% damage at range 1 with an ally on the far side of the foe.
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ FlankID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ gMapSize, 0x0202E3D8
.equ gMapUnit, 0x0202E3DC

push {r4-r7, lr}
mov r4, r0
mov r5, r1

ldr r3, =gBattleData
ldrh r3, [r3]
mov r2, #3                  @ real or simulated battle
tst r3, r2
beq End

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, FlankID
.short 0xf800
cmp r0, #0
beq End

ldrb r0, [r4, #0x10]        @ x
ldrb r1, [r5, #0x10]
sub r2, r1, r0              @ dx, holder to foe
ldrb r0, [r4, #0x11]        @ y
ldrb r3, [r5, #0x11]
sub r3, r3, r0              @ dy
mov r0, r2
mul r0, r2
mov r6, r3
mul r6, r3
add r0, r0, r6
cmp r0, #1                  @ orthogonally adjacent
bne End

add r2, r2, r1              @ x one past the foe
ldrb r1, [r5, #0x11]
add r3, r3, r1              @ y one past the foe
ldr r0, =gMapSize
mov r1, #0
ldrsh r6, [r0, r1]          @ width
cmp r2, r6
bhs End                     @ unsigned: also rejects -1
mov r1, #2
ldrsh r6, [r0, r1]          @ height
cmp r3, r6
bhs End

ldr r0, =gMapUnit
ldr r0, [r0]
lsl r3, r3, #2
ldr r0, [r0, r3]
ldrb r0, [r0, r2]           @ deployment id on that tile
cmp r0, #0
beq End
ldrb r1, [r4, #0x0B]
cmp r0, r1                  @ the holder's own old tile does not count
beq End
eor r0, r1
mov r1, #0x80               @ blue and green are on one side, red the other
tst r0, r1
bne End

mov r1, #0x5A
ldrsh r2, [r4, r1]          @ attack
mov r1, #0x5C
ldrsh r3, [r5, r1]          @ foe defense
sub r0, r2, r3
ble End
lsr r0, r0, #1
add r2, r2, r0
mov r1, #0x5A
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD FlankID
