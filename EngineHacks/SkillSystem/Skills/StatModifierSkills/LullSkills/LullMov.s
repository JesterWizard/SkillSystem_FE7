.thumb
.align

@ Lull Mov: movement is spent before a battle, so there is nothing to cancel
@ during it. Instead, after combat the holder ends Rally Mov on the foe.
@
@ PostCombatSkills convention: r0 = active unit, r1 = &gBattleTarget, or 0
@ when the action had no defender.

.equ GetUnit,     0x08018D0C
.equ BwlGetEntry, 0x080A0550
.equ BWL_RALLY_BYTE, 0x0F
.equ BWL_PID_MAX,    0x45
.equ RALLY_FLAG_MOV, 0x40

.equ LullMovID, SkillTester+4

.macro blh to
	ldr r3, =\to
	mov lr, r3
	.short 0xf800
.endm

.global LullMov
.type LullMov, %function
LullMov:
push {r4-r6, lr}
cmp r1, #0
beq Done
mov r4, r0              @ attacker
mov r6, r1              @ defender's battle copy, for the skill lookup
ldrb r0, [r6, #0x0B]
blh GetUnit
mov r5, r0              @ defender

ldrb r0, [r4, #0x13]
cmp r0, #0
beq Defender            @ a fallen holder does nothing
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, LullMovID
.short 0xf800
cmp r0, #0
beq Defender
mov r0, r5
bl EndRallyMov

Defender:
ldrb r0, [r5, #0x13]
cmp r0, #0
beq Done
ldr r0, SkillTester
mov lr, r0
mov r0, r6
ldr r1, LullMovID
.short 0xf800
cmp r0, #0
beq Done
mov r0, r4
bl EndRallyMov

Done:
pop {r4-r6}
pop {r0}
bx r0

@ r0 = unit. Only characters with a BWL entry can be rallied.
EndRallyMov:
push {lr}
ldr r0, [r0]
cmp r0, #0
beq Ended
ldrb r0, [r0, #4]
cmp r0, #0
beq Ended
cmp r0, #BWL_PID_MAX
bhi Ended
blh BwlGetEntry
cmp r0, #0
beq Ended
ldrb r1, [r0, #BWL_RALLY_BYTE]
mov r2, #RALLY_FLAG_MOV
bic r1, r2
strb r1, [r0, #BWL_RALLY_BYTE]
Ended:
pop {r0}
bx r0

.ltorg
.align
SkillTester:
@POIN SkillTester
@WORD LullMovID
