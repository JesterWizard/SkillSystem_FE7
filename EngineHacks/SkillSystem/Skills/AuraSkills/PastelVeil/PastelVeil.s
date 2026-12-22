.thumb
.align

@ PastelVeil: an ally within 3 tiles cures this unit's poison when it fights.
@ Pre-battle loop: r0 = battle unit. Real battles only, not the forecast.

.equ PastelVeilID, AuraSkillCheck+4
.equ gBattleData, 0x0203A3D8
.equ GetUnit, 0x08018D0D

push {r4, lr}
mov r4, r0
ldr r3, =gBattleData
ldrh r3, [r3]
mov r2, #1                  @ real battle
tst r3, r2
beq End
mov r0, #0x30               @ status, low nibble 1 = poison
ldrb r0, [r4, r0]
mov r2, #0x0F
and r0, r2
cmp r0, #1
bne End
mov r0, r4
ldr r1, PastelVeilID
ldr r3, AuraSkillCheck
mov lr, r3
mov r2, #0                  @ allies
mov r3, #3                  @ range
.short 0xf800
cmp r0, #0
beq End
mov r1, #0x30
mov r0, #0
strb r0, [r4, r1]
ldr r3, =GetUnit
ldrb r0, [r4, #0x0B]
mov lr, r3
.short 0xf800
cmp r0, #0
beq End
mov r1, #0x30
mov r2, #0
strb r2, [r0, r1]
End:
pop {r4}
pop {r0}
bx r0

.ltorg
.align

AuraSkillCheck:
@POIN NewAuraSkillCheck
@WORD PastelVeilID
