.thumb

@ Combat Art commands in the Skills submenu. Choosing one marks the attack
@ with the art id and continues as the vanilla Attack command; CombatArtRoll
@ then makes the matching skill proc, and Proc_CombatArtCost charges the
@ weapon's durability.

.equ gAttackMarker,      0x0203F101
.equ gActiveUnit,        0x03004690
.equ CanUnitUseAsWeapon, 0x080161A4
.equ AttackUsability,    0x0802357C
.equ AttackEffect,       0x08021A3D
.equ FIRST_ART,          6

.macro art_command name, id
.global \name\()Usability
.type \name\()Usability, %function
.global \name\()Effect
.type \name\()Effect, %function
\name\()Usability:
    mov r2, #\id
    b CombatArtUsability
\name\()Effect:
    mov r2, #\id
    b CombatArtEffect
.endm

art_command Adept, 6
art_command Aether, 7
art_command Astra, 8
art_command DragonFang, 9
art_command Glacies, 10
art_command Ignis, 11
art_command Luna, 12
art_command Sol, 13
art_command SureShot, 14

@ r0 = menu, r1 = menu item (both passed on), r2 = art id
CombatArtEffect:
    ldr r3, =gAttackMarker
    strb r2, [r3]
    ldr r3, =AttackEffect
    bx r3

@ r0 = command definition, r1 = row, r2 = art id. 1 = shown, 3 = hidden.
@ Needs the skill, a usable weapon with more uses than the art costs, and a
@ target in reach.
CombatArtUsability:
    push {r4-r7, lr}
    mov r5, r0
    mov r6, r1
    mov r7, r2
    ldr r0, =gActiveUnit
    ldr r4, [r0]
    ldr r0, [r4, #0x0C]
    mov r1, #0x40           @ has moved after acting (canto)
    tst r0, r1
    bne CombatArtUsability_No

    ldr r1, =CombatArtSkillIDs
    add r1, r1, r7
    sub r1, #FIRST_ART
    ldrb r1, [r1]
    mov r0, r4
    ldr r3, =SkillTester
    mov lr, r3
    .short 0xF800
    cmp r0, #0
    beq CombatArtUsability_No

    ldr r0, =CombatArtCostTable
    ldrb r7, [r0, r7]       @ extra uses the art costs
    add r4, #0x1E           @ inventory
    mov r6, #0
CombatArtUsability_Item:
    ldrh r1, [r4, r6]
    cmp r1, #0
    beq CombatArtUsability_No
    ldr r0, =gActiveUnit
    ldr r0, [r0]
    ldr r3, =CanUnitUseAsWeapon
    mov lr, r3
    .short 0xF800
    cmp r0, #0
    beq CombatArtUsability_Next
    ldrh r0, [r4, r6]
    lsr r0, r0, #8          @ uses left
    cmp r0, r7
    bhi CombatArtUsability_Target
CombatArtUsability_Next:
    add r6, #2
    cmp r6, #10
    blt CombatArtUsability_Item
    b CombatArtUsability_No

CombatArtUsability_Target:
    mov r0, r5
    mov r1, #0
    ldr r3, =AttackUsability
    mov lr, r3
    .short 0xF800
    cmp r0, #1
    bne CombatArtUsability_No
    mov r0, #1
    b CombatArtUsability_End
CombatArtUsability_No:
    mov r0, #3
CombatArtUsability_End:
    pop {r4-r7}
    pop {r1}
    bx r1

.ltorg
.align
