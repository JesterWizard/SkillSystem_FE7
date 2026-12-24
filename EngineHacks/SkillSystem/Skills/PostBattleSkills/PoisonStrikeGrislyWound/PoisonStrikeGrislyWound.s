@ Poison Strike / Grisly Wound: after combat, the foe loses 20% of max HP
@ (never below 1). Poison Strike only when the holder started the fight,
@ Grisly Wound whenever the holder fought.
@
@ PostCombatSkills convention: r0 = active unit, r1 = &gBattleTarget, or 0
@ when the action had no defender. gBattleTarget is only a copy, so HP is
@ written to the Unit looked up from its index.

.thumb
.equ PoisonStrikeID,    SkillTester+4
.equ GrislyWoundID,     PoisonStrikeID+4
.equ NeedsBattleDamage, GrislyWoundID+4

.equ GetUnit,      0x08018D0C
.equ Div,          0x080BFC88
.equ ActionStruct, 0x0203A85C
.equ BattleActor,  0x0203A3F0
.equ BattleTarget, 0x0203A470

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

.global PoisonStrike
.type PoisonStrike, %function
.thumb_func
PoisonStrike:
push {r4-r7, lr}
bl GetCombatants        @ r4 = active unit, r5 = defending unit
cmp r0, #0
beq PoisonEnd
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, PoisonStrikeID
.short 0xf800
cmp r0, #0
beq PoisonEnd
bl WoundDefender
PoisonEnd:
pop {r4-r7}
pop {r0}
bx r0

.global GrislyWound
.type GrislyWound, %function
.thumb_func
GrislyWound:
push {r4-r7, lr}
bl GetCombatants
cmp r0, #0
beq GrislyEnd
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, GrislyWoundID
.short 0xf800
cmp r0, #0
beq GrislyDefending
bl WoundDefender
GrislyDefending:
ldr r0, SkillTester
mov lr, r0
ldr r0, =BattleTarget   @ skill lookup needs the battle copy's weapon
ldr r1, GrislyWoundID
.short 0xf800
cmp r0, #0
beq GrislyEnd
ldr r6, =BattleTarget   @ struck by the defender
ldr r7, =BattleActor
mov r0, r4
bl Wound
GrislyEnd:
pop {r4-r7}
pop {r0}
bx r0

@ out: r0 = 0 unless this was a fight between two units
GetCombatants:
push {lr}
mov r4, r0
mov r5, r1
mov r0, #0
cmp r5, #0
beq CombatantsDone
ldr r1, =ActionStruct
ldrb r1, [r1, #0x11]
cmp r1, #2              @ UNIT_ACTION_COMBAT
bne CombatantsDone
ldrb r0, [r5, #0x0B]
blh GetUnit
mov r5, r0
mov r0, #1
CombatantsDone:
pop {r1}
bx r1

WoundDefender:
push {lr}
ldr r6, =BattleActor    @ struck by the initiator
ldr r7, =BattleTarget
mov r0, r5
bl Wound
pop {r0}
bx r0

@ r0 = unit to wound, r6 = striker's battle struct, r7 = victim's
Wound:
push {r4, lr}
mov r4, r0
ldrb r0, [r4, #0x13]
cmp r0, #0
beq WoundDone           @ already dead
ldr r0, NeedsBattleDamage
cmp r0, #0
beq Deal
mov r2, #0x5A
ldrsh r1, [r6, r2]      @ striker's attack
cmp r1, #0xFF
beq WoundDone           @ could not attack
mov r2, #0x5C
ldrsh r0, [r7, r2]      @ victim's defense
cmp r0, r1
bge WoundDone           @ does no damage
Deal:
ldrb r0, [r4, #0x12]
lsl r0, r0, #1
mov r1, #10
blh Div                 @ 20% of max HP
ldrb r1, [r4, #0x13]
sub r1, r1, r0
cmp r1, #1
bge StoreHP
mov r1, #1
StoreHP:
strb r1, [r4, #0x13]
WoundDone:
pop {r4}
pop {r0}
bx r0

.ltorg
.align
SkillTester:
@POIN SkillTester
@WORD PoisonStrikeID
@WORD GrislyWoundID
@WORD NeedsBattleDamage
