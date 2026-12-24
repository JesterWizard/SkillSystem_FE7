@ Acrobat: every tile the unit can enter costs 1.
@
@ Replaces FE7 GetUnitMovementCost (0x080187D4, r0 = unit, returns its terrain
@ cost table). Every mover, AI and danger zone path reads costs through it.
@ For an Acrobat holder the table is copied to gAcrobatMoveCost with all
@ passable entries set to 1; impassable terrain (-1) stays impassable.

.thumb
.equ AcrobatID, SkillTester+4

.equ WeatherId,        0x0202BC0D  @ gPlaySt.chapterWeatherId
.equ BallistaCost,     0x08BE3C98
.equ gAcrobatMoveCost, 0x0203FDAC  @ 0x44 bytes, see asm/ram_map_ewram.s
.equ TerrainCount,     0x41

.global AcrobatCheck
.type AcrobatCheck, %function
.thumb_func
AcrobatCheck:
push {r4, r5, lr}
mov r4, r0              @ unit
ldr r0, [r4, #0x0C]
mov r1, #0x80
lsl r1, #4              @ 0x800, in a ballista
tst r0, r1
beq ByWeather
ldr r5, =BallistaCost
b HaveTable
ByWeather:
ldr r0, =WeatherId
ldrb r0, [r0]
ldr r1, [r4, #0x04]     @ class
mov r2, #0x3C           @ rain table
cmp r0, #4
beq LoadTable
mov r2, #0x40           @ snow table
cmp r0, #1
beq LoadTable
cmp r0, #2
beq LoadTable
mov r2, #0x38           @ normal table
LoadTable:
ldr r5, [r1, r2]
HaveTable:
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, AcrobatID
.short 0xf800
cmp r0, #0
beq Done
ldr r4, =gAcrobatMoveCost
mov r2, #0
CopyLoop:
ldrb r3, [r5, r2]
cmp r3, #0xFF
beq Store
mov r3, #1
Store:
strb r3, [r4, r2]
add r2, #1
cmp r2, #TerrainCount
blt CopyLoop
mov r5, r4
Done:
mov r0, r5
pop {r4, r5}
pop {r1}
bx r1

.ltorg
.align
SkillTester:
@POIN SkillTester
@WORD AcrobatID
