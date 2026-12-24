@ No weapon experience for a weapon type the unit has no rank in (Shadowgift
@ and Lumina let a unit use one). Hack by Stan, re-derived for FE7.
@
@ Replaces 0x08029B74-0x08029B7B inside GetBattleNewWExp (0x08029AFC):
@ r4 = &BattleUnit.weaponType, r5 = &BattleUnit.unit.ranks, r7 = BattleUnit.
.thumb
ldrb r1, [r4]
add r0, r1, r5
ldrb r6, [r0]           @ current weapon exp
cmp r6, #0
beq NoGains
mov r0, r7
ldr r3, =0x08029B7D
bx r3
NoGains:
ldr r3, =0x08029B59     @ return -1
bx r3
.ltorg
