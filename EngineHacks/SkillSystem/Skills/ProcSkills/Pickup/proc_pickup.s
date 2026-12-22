.thumb
.align

@ Pickup: luck% on a lethal hit by the initiator, the foe drops its last item.
@ Battle proc loop: r0 = attacker, r1 = defender, r2 = hit, r3 = battle data.

.equ PickupID, SkillTester+4
.equ d100Result, 0x0802857D
.equ gBattleActor, 0x0203A3F0

push {r4-r7, lr}
mov r4, r0
mov r5, r1
mov r6, r2
mov r7, r3
ldr r0, [r6]
mov r1, #2                  @ miss
tst r0, r1
bne End
ldr r0, =gBattleActor
cmp r0, r4
bne End
ldr r1, PickupID
mov r0, r4
ldr r3, SkillTester
mov lr, r3
.short 0xf800
cmp r0, #0
beq End
ldrb r0, [r4, #0x19]        @ luck
mov r1, r4
ldr r3, =d100Result
mov lr, r3
.short 0xf800
cmp r0, #1
bne End
mov r0, #4
ldrsh r0, [r7, r0]          @ damage
ldrb r1, [r5, #0x13]
cmp r0, r1
blt End                     @ the foe survives
ldrb r0, [r5, #0x0D]
mov r1, #0x10               @ US_DROP_ITEM
orr r0, r1
strb r0, [r5, #0x0D]
End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD PickupID
