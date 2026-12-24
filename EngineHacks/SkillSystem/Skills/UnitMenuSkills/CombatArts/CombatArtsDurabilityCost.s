.thumb
.align

.global Proc_CombatArtCost
.type Proc_CombatArtCost, %function

@ Proc loop, once per strike. r0 = attacker, r1 = defender.
@ Takes the art's extra uses from the attacker's weapon. It stops at 1 use, so
@ the strike itself still breaks the weapon the vanilla way.
Proc_CombatArtCost:
    ldr r2, =0x0203A3F0     @ gBattleActor
    cmp r0, r2
    bne Proc_CombatArtCost_End
    ldr r2, =0x0203F101     @ attack marker
    ldrb r2, [r2]
    cmp r2, #6
    blo Proc_CombatArtCost_End
    cmp r2, #14
    bhi Proc_CombatArtCost_End
    ldr r3, [r0, #0x4C]     @ weapon attributes
    mov r1, #0x8            @ unbreakable
    tst r3, r1
    bne Proc_CombatArtCost_End
    ldr r1, =CombatArtCostTable
    ldrb r2, [r1, r2]
    mov r1, #0x49           @ uses byte of the battle weapon
    ldrb r3, [r0, r1]
    cmp r3, #0
    beq Proc_CombatArtCost_End
    sub r3, r3, r2
    cmp r3, #1
    bge Proc_CombatArtCost_Store
    mov r3, #1
Proc_CombatArtCost_Store:
    strb r3, [r0, r1]
Proc_CombatArtCost_End:
    bx lr

.ltorg
.align
