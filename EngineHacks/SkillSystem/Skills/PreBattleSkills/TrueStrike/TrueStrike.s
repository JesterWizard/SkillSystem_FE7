.thumb
.align

@ TrueStrike: The wielder hits whichever of the foe's Def or Res is lower.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ TrueStrikeID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ DEFENSE, 0x5C
.equ MAGIC_WEAPON, 0x42

push {r4-r7, lr}
mov r4, r0
mov r5, r1

@ no live opponent on the stat screen
ldr r3, =gBattleData
ldrb r3, [r3]
cmp r3, #4
beq End
ldr r3, [r5, #4]
cmp r3, #0
beq End

@ the foe has the skill: move our defense to the lower of Def and Res,
@ keeping whatever bonuses are already in the battle stat
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, TrueStrikeID
.short 0xf800
cmp r0, #0
beq End

ldrb r2, [r4, #0x17]        @ Def
ldrb r3, [r4, #0x18]        @ Res
ldr r0, [r5, #0x4C]
mov r1, #MAGIC_WEAPON
tst r0, r1
beq Physical
mov r0, r3                  @ targeted stat is Res
b GotTarget
Physical:
mov r0, r2
GotTarget:
cmp r2, r3
ble GotLow
mov r2, r3
GotLow:
sub r0, r0, r2              @ targeted - lower
ble End
mov r1, #DEFENSE
ldrsh r2, [r4, r1]
sub r2, r2, r0
bpl Store
mov r2, #0
Store:
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD TrueStrikeID
