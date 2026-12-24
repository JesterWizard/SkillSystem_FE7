.thumb
.syntax unified

@ Helpers for chapter events, reached through the stubs of EventTools.event.

.equ gMapUnit, 0x0202E3DC
.equ GetUnit, 0x08018D0C
.equ UnitRescue, 0x08017DE4
.equ CreateItem, 0x08016174
.equ AddItemToConvoy, 0x0802E790
.equ RefreshEntityMaps, 0x08019ABC
.equ RefreshUnitSprites, 0x08025724

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

@ r0 = bytes: rescuer x, y, rescued x, y. Does nothing if a tile is empty.
.global EventRescue
.type EventRescue, %function
EventRescue:
    push    {r4, r5, lr}
    adds    r4, r0, #0
    bl      UnitAt
    cmp     r0, #0
    beq     RescueEnd
    adds    r5, r0, #0
    lsrs    r0, r4, #16
    bl      UnitAt
    cmp     r0, #0
    beq     RescueEnd
    adds    r1, r0, #0
    adds    r0, r5, #0
    blh     UnitRescue
    blh     RefreshEntityMaps
    blh     RefreshUnitSprites
RescueEnd:
    pop     {r4, r5}
    pop     {r0}
    bx      r0

@ r0 = x | y << 8; returns the unit there or 0
UnitAt:
    push    {lr}
    lsls    r1, r0, #24
    lsrs    r1, r1, #24             @ x
    lsls    r2, r0, #16
    lsrs    r2, r2, #24             @ y
    ldr     r3, =gMapUnit
    ldr     r3, [r3]
    lsls    r2, r2, #2
    ldr     r3, [r3, r2]
    ldrb    r0, [r3, r1]
    cmp     r0, #0
    beq     NoUnit
    blh     GetUnit
NoUnit:
    pop     {r1}
    bx      r1

@ r0 = list of item ids, one byte each, ending in 0
.global EventSendToConvoy
.type EventSendToConvoy, %function
EventSendToConvoy:
    push    {r4, lr}
    adds    r4, r0, #0
NextItem:
    ldrb    r0, [r4]
    cmp     r0, #0
    beq     ConvoyEnd
    blh     CreateItem
    blh     AddItemToConvoy
    adds    r4, #1
    b       NextItem
ConvoyEnd:
    pop     {r4}
    pop     {r0}
    bx      r0

@ r0 = chapter-style trap list. The game's loader (0x80345EC) always reads the
@ chapter's own list, so enter it past that lookup with ours: same stack
@ frame, r5 = list, at its loop test.
.global EventAddTraps
.type EventAddTraps, %function
EventAddTraps:
    push    {r4, r5, lr}
    sub     sp, #4
    adds    r5, r0, #0
    ldr     r0, =0x0803468B
    bx      r0

.align
.ltorg
