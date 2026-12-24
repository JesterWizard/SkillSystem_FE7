.thumb

@ Table-driven battle stat skills and Combat Art bonuses (original by Vesly).
@ Rows are in Tables/NightmareModules/Misc/ModularPreBattleTable.event.
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.
@
@ Row (64 bytes): +1 skill id (0 ends the table, 0xFF row is off), +2 art id
@ (0 = always; else only for the attacker using that art), +4 up to 20 triples
@ of stat offset, operation, value. A stat offset outside 0x5A-0x6C ends the row.

.equ gBattleActor,  0x0203A3F0
.equ gAttackMarker, 0x0203F101
.equ DivSigned,     0x080BFC88
.equ ROW_SIZE,      64

.macro blh to
    ldr r3, =\to
    mov lr, r3
    .short 0xf800
.endm

.global ModularPreBattleSkill
.type ModularPreBattleSkill, %function

ModularPreBattleSkill:
    push {r4-r7, lr}
    mov r4, r0
    ldr r5, =ModularPreBattleTable

Row:
    ldrb r0, [r5, #1]
    cmp r0, #0
    beq Done
    cmp r0, #0xFF
    beq NextRow

    ldrb r1, [r5, #2]               @ art id
    cmp r1, #0
    beq HasSkill
    ldr r2, =gBattleActor
    cmp r4, r2
    bne NextRow
    ldr r2, =gAttackMarker
    ldrb r2, [r2]
    cmp r1, r2
    bne NextRow

HasSkill:
    mov r0, r4
    ldrb r1, [r5, #1]
    blh SkillTester
    cmp r0, #0
    beq NextRow
    mov r6, #4                      @ offset of the next triple

Triple:
    cmp r6, #ROW_SIZE
    bge NextRow
    ldrb r7, [r5, r6]               @ stat: an even offset into the battle unit
    cmp r7, #0x5A
    blo NextRow
    cmp r7, #0x6C
    bhi NextRow
    mov r0, #1
    tst r7, r0
    bne NextRow
    add r6, #1
    ldrb r2, [r5, r6]               @ operation
    add r6, #1
    ldrb r3, [r5, r6]               @ value
    add r6, #1
    ldrsh r0, [r4, r7]
    cmp r2, #1
    beq Add
    cmp r2, #2
    beq Sub
    cmp r2, #3
    beq Fraction
    cmp r2, #4
    beq Shift
    b NextRow

Add:
    add r0, r0, r3
    b Clamp
Sub:
    sub r0, r0, r3
    b Clamp
Fraction:                           @ 0xXY: multiply by X, divide by Y
    lsr r1, r3, #4
    mul r0, r1
    lsl r1, r3, #28
    lsr r1, r1, #28
    beq Triple                      @ divide by zero: leave the stat alone
    blh DivSigned
    b Clamp
Shift:                              @ 0xXY: shift left X, then right Y
    lsr r1, r3, #4
    lsl r0, r1
    lsl r3, r3, #28
    lsr r3, r3, #28
    asr r0, r3

Clamp:
    cmp r0, #0
    bge NotNegative
    mov r0, #0
NotNegative:
    mov r1, #0x7F
    cmp r7, #0x60                   @ hit may go to 255
    bne Cap
    mov r1, #0xFF
Cap:
    cmp r0, r1
    ble Store
    mov r0, r1
Store:
    strh r0, [r4, r7]
    b Triple

NextRow:
    add r5, #ROW_SIZE
    b Row

Done:
    pop {r4-r7}
    pop {r0}
    bx r0

.ltorg
.align
