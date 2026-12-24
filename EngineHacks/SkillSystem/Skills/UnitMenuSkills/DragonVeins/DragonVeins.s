@ Dragon Vein unit menu command. A unit with Dragon's Blood standing on a
@ listed tile can use it once: it sets the entry's flag, runs the entry's event
@ and ends the unit's action.
@
@ DragonVeinList entries are 8 bytes: chapter, x, y, flag, event pointer.
@ Chapter 0xFF ends the list.

.thumb
.equ DragonsBloodID, SkillTester+4
.equ DragonVeinList, DragonsBloodID+4

.equ ActiveUnit,    0x03004690
.equ ChapterIndex,  0x0202BC06
.equ ActionData,    0x0203A85C
.equ CheckFlag,     0x080798F8
.equ SetFlag,       0x080798E4
.equ CallEvent,     0x0800AF5C

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global DragonVeinUsability
.type DragonVeinUsability, %function
.thumb_func
DragonVeinUsability:
push {r4, lr}
ldr r4, =ActiveUnit
ldr r4, [r4]
ldr r0, [r4, #0x0C]
mov r1, #0x40           @ already moved (canto)
tst r0, r1
bne Unusable
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, DragonsBloodID
.short 0xf800
cmp r0, #0
beq Unusable
bl FindVein
cmp r0, #0
beq Unusable
mov r0, #1
b UsabilityDone
Unusable:
mov r0, #3
UsabilityDone:
pop {r4}
pop {r1}
bx r1

.global DragonVeinEffect
.type DragonVeinEffect, %function
.thumb_func
DragonVeinEffect:
push {r4, r5, lr}
ldr r4, =ActiveUnit
ldr r4, [r4]
bl FindVein
cmp r0, #0
beq EffectDone
mov r5, r0
ldrb r0, [r5, #3]
blh SetFlag
ldr r0, =ActionData
mov r1, #1              @ UNIT_ACTION_WAIT
strb r1, [r0, #0x11]
ldr r0, [r5, #4]
blh CallEvent
EffectDone:
mov r0, #0x17           @ close the menu
pop {r4, r5}
pop {r1}
bx r1

@ r4 = unit. Returns its unused entry, or 0.
FindVein:
push {r5, lr}
ldr r5, DragonVeinList
VeinLoop:
ldrb r0, [r5]
cmp r0, #0xFF
beq NoVein
ldr r1, =ChapterIndex
ldrb r1, [r1]
cmp r0, r1
bne NextVein
ldrb r0, [r5, #1]
ldrb r1, [r4, #0x10]
cmp r0, r1
bne NextVein
ldrb r0, [r5, #2]
ldrb r1, [r4, #0x11]
cmp r0, r1
bne NextVein
ldrb r0, [r5, #3]
blh CheckFlag
cmp r0, #0
bne NextVein
mov r0, r5
b FindDone
NextVein:
add r5, #8
b VeinLoop
NoVein:
mov r0, #0
FindDone:
pop {r5}
pop {r1}
bx r1

.ltorg
.align
SkillTester:
@POIN SkillTester
@WORD DragonsBloodID
@POIN DragonVeinList
