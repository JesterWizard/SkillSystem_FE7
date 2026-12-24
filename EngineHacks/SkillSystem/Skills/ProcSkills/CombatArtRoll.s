.thumb

@ A Combat Art (unit menu) makes its skill's proc certain for that battle and
@ keeps the other art skills from rolling. Art ids 6..14 are written to
@ gAttackMarker by the art commands (CombatArts.s); the other values in that
@ byte (3 Lunge, 4 Mercy, 5 Gamble, 17 Detonate) leave the rolls alone.

.equ gAttackMarker, 0x0203F101
.equ gBattleActor,  0x0203A3F0
.equ d100Result,    0x0802857D
.equ FIRST_ART,     6
.equ LAST_ART,      14

.global CombatArtRoll
.type CombatArtRoll, %function
.global ClearAttackMarker
.type ClearAttackMarker, %function

@ r0 = proc rate, r1 = battle unit, r2 = the art id of the rolling skill.
@ Returns 1 if the skill procs.
CombatArtRoll:
    ldr r3, =gAttackMarker
    ldrb r3, [r3]
    cmp r3, #FIRST_ART
    blo CombatArtRoll_Chance
    cmp r3, #LAST_ART
    bhi CombatArtRoll_Chance
    push {r3}
    ldr r3, =gBattleActor
    cmp r1, r3
    pop {r3}
    bne CombatArtRoll_Chance
    mov r0, #0
    cmp r3, r2
    bne CombatArtRoll_Done
    mov r0, #1
CombatArtRoll_Done:
    bx lr
CombatArtRoll_Chance:
    push {lr}
    ldr r3, =d100Result
    mov lr, r3
    .short 0xf800
    pop {r3}
    bx r3

@ Post-battle loop and unit menu: the marker is spent.
ClearAttackMarker:
    ldr r0, =gAttackMarker
    mov r1, #0
    strb r1, [r0]
    bx lr

.ltorg
.align
