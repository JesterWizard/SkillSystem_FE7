.thumb
.syntax unified

@ Battle stats on the map combat boxes (animations off).
@ Hooked over the epilogue of the box drawing routine (0x806FD2C), where
@ [r7] = proc and [r7+4] = box number (0 or 1).

.equ gMapAnimSt, 0x0203E0FC
.equ gActionData, 0x0203A85C
.equ gBg0Tm, 0x02022C60
.equ Decompress, 0x08013168
.equ ApplyPaletteExt, 0x08001084
.equ GetBgChrOffset, 0x08001398
.equ EnableBgSync, 0x08000FFC
.equ PutNumber, 0x0806F530
.equ LoadDigits, 0x0806F4FC

.equ NameTile, 0xA0             @ unit names use 0x80-0x9F
.equ NameAttr, 0x3000 + NameTile    @ palette 3
.equ NumberTile, 0x5020
.equ ACTION_STAFF, 3

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global BattleStatsBox
.type BattleStatsBox, %function
BattleStatsBox:
    ldr     r0, =gMapAnimSt
    movs    r1, #0x5E
    ldrb    r1, [r0, r1]
    cmp     r1, #2              @ only a fight between two units
    bne     Epilogue
    push    {r4, r5, r6}
    ldr     r1, [r7, #4]
    movs    r2, #20
    muls    r1, r2
    adds    r4, r0, r1          @ this box's entry
    movs    r1, #1
    ldr     r2, [r7, #4]
    subs    r1, r1, r2
    movs    r2, #20
    muls    r1, r2
    adds    r1, r0, r1
    ldr     r6, [r1]            @ the other battle unit

    ldrb    r1, [r4, #0x11]     @ box y
    lsls    r1, r1, #5
    ldrb    r2, [r4, #0x10]     @ box x
    adds    r1, r1, r2
    lsls    r1, r1, #1
    ldr     r5, =gBg0Tm
    adds    r5, r5, r1          @ top left of the box
    ldr     r4, [r4]            @ this battle unit

    movs    r0, #1              @ the taller box art, over the vanilla tiles
    blh     GetBgChrOffset
    ldr     r1, =0x06000020
    adds    r1, r1, r0
    ldr     r0, =BattleStatBoxGraphics
    blh     Decompress
    movs    r0, #0x20           @ its last tile covered the digit 0
    blh     LoadDigits
    movs    r0, #0
    blh     GetBgChrOffset
    ldr     r1, =0x06000000 + NameTile * 32
    adds    r1, r1, r0
    ldr     r0, =BattleStatNames
    blh     Decompress
    ldr     r0, =BattleStatPalette
    movs    r1, #0x60
    movs    r2, #0x20
    blh     ApplyPaletteExt

    @ names: HIT (2 tiles), DMG (3), CRT (2), AS (3); rows 4 and 5
    ldr     r0, =NameAttr
    movs    r1, #((4 * 32 + 1) * 2 >> 1)
    movs    r2, #2
    bl      PutName             @ r0 = next tile
    movs    r1, #((4 * 32 + 6) * 2 >> 1)
    movs    r2, #3
    bl      PutName
    movs    r1, #((5 * 32 + 1) * 2 >> 1)
    movs    r2, #2
    bl      PutName
    movs    r1, #((5 * 32 + 6) * 2 >> 1)
    movs    r2, #3
    bl      PutName

    ldr     r0, =gActionData
    ldrb    r0, [r0, #0x11]
    cmp     r0, #ACTION_STAFF   @ a staff has no fight numbers
    beq     Sync

    movs    r0, #0x64           @ hit
    ldrh    r0, [r4, r0]
    movs    r1, #((4 * 32 + 5) * 2 >> 1)
    movs    r2, #3
    bl      PutValue
    movs    r0, #0x5A           @ attack
    ldrsh   r0, [r4, r0]
    movs    r1, #0x5C           @ their defense
    ldrsh   r1, [r6, r1]
    subs    r0, r0, r1
    bpl     Damage
    movs    r0, #0
Damage:
    movs    r1, #((4 * 32 + 10) * 2 >> 1)
    movs    r2, #2
    bl      PutValue
    movs    r0, #0x6A           @ crit
    ldrh    r0, [r4, r0]
    movs    r1, #((5 * 32 + 5) * 2 >> 1)
    movs    r2, #3
    bl      PutValue
    movs    r0, #0x5E           @ attack speed
    ldrsh   r0, [r4, r0]
    cmp     r0, #0
    bge     Speed
    movs    r0, #0
Speed:
    movs    r1, #((5 * 32 + 10) * 2 >> 1)
    movs    r2, #2
    bl      PutValue
Sync:
    movs    r0, #1
    blh     EnableBgSync
    pop     {r4, r5, r6}
Epilogue:
    add     sp, #0xC            @ the four instructions this hook replaced
    pop     {r4, r7}
    pop     {r0}
    bx      r0

@ r0 = tile entry, r1 = cell offset from the box, r2 = width. r5 = box.
@ Returns the next tile entry in r0. Leaf.
PutName:
    lsls    r1, r1, #1
    adds    r1, r1, r5
NameLoop:
    strh    r0, [r1]
    adds    r1, #2
    adds    r0, #1
    subs    r2, #1
    bne     NameLoop
    bx      lr

@ r0 = value, r1 = cell offset of the last digit, r2 = digits. r5 = box.
PutValue:
    push    {r4, lr}
    sub     sp, #4
    movs    r3, #0
    str     r3, [sp]            @ fill for unused cells
    adds    r3, r2, #0
    lsls    r1, r1, #1
    adds    r4, r1, r5
    adds    r1, r0, #0
    adds    r0, r4, #0
    ldr     r2, =PutNumber
    mov     lr, r2
    ldr     r2, =NumberTile
    .short  0xf800
    add     sp, #4
    pop     {r4}
    pop     {r0}
    bx      r0

.align
.ltorg
