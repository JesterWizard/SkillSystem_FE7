.thumb

@ Replaces the start of FE7's death quote routine (0x08079624, r0 = char id).
@ A captured enemy is carried off, not killed, so its quote is not shown. The
@ flag the quote would have set is still set, or a "defeat the boss" chapter
@ could not be won by capturing the boss.

.equ gActiveUnit,   0x03004690
.equ gBattleTarget, 0x0203A470
.equ gChapterData,  0x0202BBF8
.equ FindQuote,     0x080793B0      @ (char, table), 12-byte rows, flag at +8
.equ FindQuote2,    0x08079368      @ (char, table), 16-byte rows, flag at +12
.equ SetFlag,       0x080798E4
.equ Resume,        0x0807962D

.macro blh to
    ldr r3, =\to
    mov lr, r3
    .short 0xf800
.endm

.global StopDeathQuote
.type StopDeathQuote, %function

StopDeathQuote:
    push {r4, r5, r6, lr}
    lsl r0, r0, #24
    lsr r5, r0, #24

    ldr r0, =gActiveUnit
    ldr r0, [r0]
    mov r1, #0xC0
    ldrb r2, [r0, #0xB]
    tst r2, r1
    bne Vanilla                     @ only a player captures
    ldr r1, [r0, #0xC]
    lsl r1, r1, #1                  @ bit 30: the capture command
    bpl Vanilla
    ldr r1, =gBattleTarget
    mov r2, #0x80
    ldrb r3, [r1, #0xB]
    tst r3, r2
    beq Vanilla
    ldrb r2, [r1, #0x13]
    cmp r2, #0
    bne Vanilla
    ldr r2, [r1]
    ldrb r2, [r2, #4]
    cmp r2, r5
    bne Vanilla

    ldr r1, =0x08079678             @ the game's own table pointers
    ldr r0, =gChapterData
    ldrb r0, [r0, #0x1B]
    cmp r0, #1
    bne HaveTable
    ldr r1, =0x0807967C
HaveTable:
    ldr r1, [r1]
    mov r0, r5
    blh FindQuote
    cmp r0, #0
    beq SecondTable
    ldr r0, [r0, #8]
    b Flag
SecondTable:
    ldr r1, =0x080796B4
    ldr r1, [r1]
    mov r0, r5
    blh FindQuote2
    cmp r0, #0
    beq Done
    ldr r0, [r0, #12]
Flag:
    blh SetFlag
Done:
    pop {r4, r5, r6}
    pop {r0}
    bx r0

Vanilla:
    ldr r6, =gChapterData           @ the displaced instructions
    ldr r3, =Resume
    bx r3

.ltorg
.align
