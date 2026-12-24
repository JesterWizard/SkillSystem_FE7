.thumb
.syntax unified

@ Battle theme lookup (replaces 0x8068110, which only knows enemy characters).
@ r0 = pointer to the left battle unit pointer's target, as vanilla passes it.
@ Returns the song id or -1.
@ 1. BattleThemeTable, for either side of the fight, any faction.
@ 2. vanilla's (character, song) table, for a non-player left unit as before.
@ The vanilla "not for player units" override after the call is NOPed.

.equ LeftUnit, 0x0203E094
.equ RightUnit, 0x0203E098
.equ Chapter, 0x0202BBF8 + 0x0E
.equ VanillaThemes, 0x08BDAF80     @ words: character, song; ends with -1

.global BattleThemeSong
.type BattleThemeSong, %function
BattleThemeSong:
    push    {r4, r5, lr}
    adds    r5, r0, #0              @ left battle unit
    ldr     r0, =LeftUnit
    ldr     r0, [r0]
    bl      Custom
    cmp     r0, #0
    bne     Done
    ldr     r0, =RightUnit
    ldr     r0, [r0]
    bl      Custom
    cmp     r0, #0
    bne     Done

    ldr     r0, [r5]
    ldrb    r2, [r0, #4]            @ character
    movs    r0, #0xC0
    ldrb    r1, [r5, #0xB]          @ faction
    tst     r0, r1
    beq     None
    ldr     r1, =VanillaThemes
    movs    r3, #1
    negs    r3, r3
Scan:
    ldr     r0, [r1]
    cmp     r0, r3
    beq     None
    cmp     r0, r2
    beq     Found
    adds    r1, #8
    b       Scan
Found:
    ldr     r0, [r1, #4]
    b       Done
None:
    movs    r0, #1
    negs    r0, r0
Done:
    pop     {r4, r5}
    pop     {r1}
    bx      r1

@ r0 = battle unit; returns its BattleThemeTable song or 0
Custom:
    ldr     r1, [r0]
    ldrb    r2, [r1, #4]            @ character
    ldr     r3, =Chapter
    ldrb    r3, [r3]
    ldr     r1, =BattleThemeTable
Entry:
    ldrb    r0, [r1]
    cmp     r0, #0
    beq     Return                  @ end of table: r0 = 0
    cmp     r0, r2
    bne     Next
    ldrb    r0, [r1, #1]
    cmp     r0, #0xFF
    beq     Song
    cmp     r0, r3
    beq     Song
Next:
    adds    r1, #4
    b       Entry
Song:
    ldrh    r0, [r1, #2]
Return:
    bx      lr

.align
.ltorg
