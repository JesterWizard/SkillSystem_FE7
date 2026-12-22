.thumb
.align

@ FactionSlayer: damage is doubled against the characters in the list.
@ Post-stats loop: r0 = unit whose attack we adjust, r1 = its opponent.

.equ FactionSlayerID, SkillTester+4
.equ UnitList, SkillTester+8

push {r4-r5, lr}
mov r4, r0
mov r5, r1
ldr r3, SkillTester
mov lr, r3
ldr r1, FactionSlayerID
.short 0xf800
cmp r0, #0
beq End
ldr r0, [r5]                @ character data
ldrb r1, [r0, #4]
ldr r2, UnitList
Next:
ldrb r0, [r2]
cmp r0, #0
beq End
add r2, #1
cmp r0, r1
bne Next
mov r2, #0x5A
ldrh r0, [r4, r2]
mov r1, #0x5C
ldrh r1, [r5, r1]
sub r1, r0, r1
ble End
add r0, r0, r1
strh r0, [r4, r2]
End:
pop {r4-r5}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD FactionSlayerID
@POIN FactionSlayerUnitList
