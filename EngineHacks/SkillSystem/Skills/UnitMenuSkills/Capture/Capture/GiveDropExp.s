.thumb

@ EXP for dropping a captured enemy. GiveDropExp takes the place of the last
@ call in the drop action's proc (a copy of 0x08B96310, see Capture.event); it
@ then blocks that proc with give_drop_exp_proc, which shows the EXP bar and any
@ level up like Steal does.

.equ gActionData,   0x0203A85C
.equ gBattleActor,  0x0203A3F0
.equ gBattleTarget, 0x0203A470
.equ gMapAnim,      0x0203E0FC
.equ gChapterData,  0x0202BBF8
.equ AfterDrop,     0x0802F38C
.equ GetUnit,       0x08018D0C
.equ NewBlocking,   0x080044F8
.equ InitActor,     0x0802A4B4      @ (unit, item slot or -1)
.equ CanGainExp,    0x08029634
.equ CheckLevelUp,  0x08029660
.equ SaveActor,     0x0802A5B4
.equ ClearMoveUnits,0x0806CCB8
.equ AddAnimActor,  0x0806EB44      @ (index, battle unit, shown unit)
.equ RefreshSprites,0x08025724

.macro blh to
    ldr r3, =\to
    mov lr, r3
    .short 0xf800
.endm

.global GiveDropExp
.type GiveDropExp, %function
.global GiveDropExpStart
.type GiveDropExpStart, %function
.global GiveDropExpEnd
.type GiveDropExpEnd, %function

GiveDropExp:
    push {r4, lr}
    mov r4, r0
    blh AfterDrop
    ldr r0, =gActionData
    ldrb r0, [r0, #0xD]             @ who was dropped
    blh GetUnit
    ldr r1, [r0]
    cmp r1, #0                      @ Drop_Dead_Enemy clears it
    bne NoExp
    mov r1, #0x80
    ldrb r2, [r0, #0xB]
    tst r2, r1
    beq NoExp
    ldr r0, =gActionData
    ldrb r0, [r0, #0xC]             @ who dropped them
    blh GetUnit
    mov r1, #0xC0
    ldrb r2, [r0, #0xB]
    tst r2, r1
    bne NoExp
    ldr r0, GiveDropExpAmount
    cmp r0, #0
    beq NoExp
    ldr r0, GiveDropExpScript
    mov r1, r4
    blh NewBlocking
NoExp:
    pop {r4}
    pop {r0}
    bx r0

GiveDropExpStart:
    push {r4, r5, lr}
    ldr r0, =gActionData
    ldrb r0, [r0, #0xC]
    blh GetUnit
    mov r4, r0
    blh ClearMoveUnits
    mov r0, r4
    mov r1, #1
    neg r1, r1
    blh InitActor

    ldr r5, =gBattleActor
    mov r0, r5
    blh CanGainExp
    lsl r0, r0, #24
    cmp r0, #0
    beq Animate
    ldr r0, =gChapterData
    ldrb r0, [r0, #0x14]
    mov r1, #0x80
    tst r0, r1
    bne Animate
    ldr r0, GiveDropExpAmount
    mov r1, r5
    add r1, #0x6E                   @ EXP gained
    strb r0, [r1]
    ldrb r1, [r5, #9]
    add r1, r1, r0
    strb r1, [r5, #9]
    mov r0, r5
    blh CheckLevelUp

Animate:
    ldr r0, =gBattleTarget          @ keep old battle data out of the pop ups
    mov r1, #0x80
    strb r1, [r0, #0xB]
    ldr r5, =gMapAnim
    mov r0, #0x5E
    mov r1, #1                      @ one actor
    strb r1, [r5, r0]
    mov r0, #0x62
    mov r1, #0                      @ no item pop up
    strb r1, [r5, r0]
    mov r0, #0
    ldr r1, =gBattleActor
    ldr r2, =gBattleActor           @ the unit too: old stats for the pop up
    blh AddAnimActor
    ldrb r0, [r4, #0x12]
    strb r0, [r5, #0xC]
    ldrb r0, [r4, #0x13]            @ not 0: skips the death check
    strb r0, [r5, #0xD]
    pop {r4, r5}
    pop {r0}
    bx r0

GiveDropExpEnd:
    push {lr}
    blh SaveActor                   @ after the pop up, which adds the gains itself
    blh ClearMoveUnits
    blh RefreshSprites
    pop {r0}
    bx r0

.ltorg
.align
GiveDropExpAmount:
@ WORD GIVE_DROP_EXP
.equ GiveDropExpScript, GiveDropExpAmount+4
@ POIN give_drop_exp_proc
