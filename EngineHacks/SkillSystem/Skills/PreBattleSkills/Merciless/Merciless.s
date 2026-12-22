.thumb
.align

@ Merciless: Crit 255 against a poisoned foe.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ MercilessID, SkillTester+4
.equ gBattleData, 0x0203A3D8
.equ CRIT, 0x66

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

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, MercilessID
.short 0xf800
cmp r0, #0
beq End

mov r0, #0x30
ldrb r0, [r5, r0]           @ status (low nibble)
mov r1, #0xF
and r0, r1
cmp r0, #1                  @ poison
bne End
mov r0, #255
mov r1, #CRIT
strh r0, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD MercilessID
