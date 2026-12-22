.thumb
.align

@ Swarm: +100% damage at range 1 when the foe has no tile it could step to.
@ Post-stats loop: r0 = unit whose attack we adjust, r1 = its opponent.

.equ SwarmID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ gMapSize, 0x0202E3D8
.equ gMapUnit, 0x0202E3DC
.equ gMapTerrain, 0x0202E3E0
.equ CanUnitCrossTerrain, 0x08018D69

push {r4-r7, lr}
mov r4, r0
mov r5, r1
ldr r3, =gBattleData
ldrh r0, [r3]
mov r1, #3                  @ real or simulated battle
tst r0, r1
beq End
ldrb r0, [r3, #2]           @ range
cmp r0, #1
bne End
ldr r3, SkillTester
mov lr, r3
mov r0, r4
ldr r1, SwarmID
.short 0xf800
cmp r0, #0
beq End

adr r6, Offsets
Next:
mov r0, #0
ldsb r0, [r6, r0]
mov r1, #1
ldsb r1, [r6, r1]
cmp r0, #0x7F
beq Surrounded
add r6, #2
ldrb r2, [r5, #0x10]
add r0, r0, r2              @ x
ldrb r2, [r5, #0x11]
add r1, r1, r2              @ y
ldr r3, =gMapSize
mov r2, #0
ldrsh r7, [r3, r2]
cmp r0, r7
bhs Next                    @ off the map
mov r2, #2
ldrsh r7, [r3, r2]
cmp r1, r7
bhs Next
ldrb r2, [r4, #0x10]        @ the holder stands here
cmp r0, r2
bne NotHolder
ldrb r2, [r4, #0x11]
cmp r1, r2
beq Next
NotHolder:
lsl r7, r1, #2
ldr r3, =gMapUnit
ldr r3, [r3]
ldr r3, [r3, r7]
ldrb r2, [r3, r0]
cmp r2, #0
beq Open
ldrb r3, [r4, #0x0B]        @ the holder's old tile is free again
cmp r2, r3
bne Next
Open:
ldr r3, =gMapTerrain
ldr r3, [r3]
ldr r3, [r3, r7]
ldrb r1, [r3, r0]
mov r0, r5
ldr r3, =CanUnitCrossTerrain
mov lr, r3
.short 0xf800
lsl r0, r0, #24
beq Next
b End                       @ the foe has somewhere to go

Surrounded:
mov r2, #0x5A
ldrh r0, [r4, r2]
mov r1, #0x5C
ldrh r1, [r5, r1]
sub r1, r0, r1
ble End
add r0, r0, r1
strh r0, [r4, r2]
End:
pop {r4-r7}
pop {r0}
bx r0

.align
Offsets:
.byte 0, -1, 0, 1, -1, 0, 1, 0, 0x7F, 0
.align
.ltorg

SkillTester:
@POIN SkillTester
@WORD SwarmID
