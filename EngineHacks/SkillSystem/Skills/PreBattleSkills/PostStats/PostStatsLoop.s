.thumb
.align

@ Second skill loop, run once both sides have their battle stats.
@ The pre-battle loop computes one side completely before the other, so a skill
@ that compares Attack Speed or Defense cannot run there.
@ Hooked at 0x802843C: r5 = actor, r4 = target, r6 is still needed afterwards.
@ Each routine gets r0 = unit to adjust, r1 = its opponent, for both sides.
@ Then the two displaced ComputeBattleUnitEffectiveStats calls run.

.equ EffectiveStats, 0x080289FD
.equ ReturnAddr, 0x0802844D

push {r6, r7}
ldr r7, PostStatsList
Loop:
ldr r3, [r7]
cmp r3, #0
beq Done
mov r0, r5
mov r1, r4
mov lr, r3
.short 0xf800
ldr r3, [r7]
mov r0, r4
mov r1, r5
mov lr, r3
.short 0xf800
add r7, #4
b Loop
Done:
pop {r6, r7}

mov r0, r5
mov r1, r4
ldr r3, =EffectiveStats
mov lr, r3
.short 0xf800
mov r0, r4
mov r1, r5
ldr r3, =EffectiveStats
mov lr, r3
.short 0xf800
ldr r3, =ReturnAddr
bx r3

.ltorg
.align

PostStatsList:
@POIN PostStatsList
