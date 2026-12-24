.thumb
@ Awestruck, during battle: -50 Hit against a foe with Attractive.
@ Pre-battle loop: r0 = unit being calculated, r1 = its opponent.
.equ AwestruckID, SkillTester+4
.equ AttractiveID, AwestruckID+4
.equ HIT, 0x60

.global Awestruck
.type Awestruck, %function
Awestruck:
push {r4-r5, lr}
mov r4, r0
mov r5, r1
cmp r5, #0
beq Done
ldr r0, [r5, #4]        @ stat screen and map UI have no live defender
cmp r0, #0
beq Done
ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, AwestruckID
.short 0xf800
cmp r0, #0
beq Done
ldr r0, SkillTester
mov lr, r0
mov r0, r5
ldr r1, AttractiveID
.short 0xf800
cmp r0, #0
beq Done
mov r1, #HIT
ldrsh r0, [r4, r1]
sub r0, #50
bpl Store
mov r0, #0
Store:
strh r0, [r4, r1]
Done:
pop {r4-r5}
pop {r0}
bx r0

.ltorg
.align
SkillTester:
@POIN SkillTester
@WORD AwestruckID
@WORD AttractiveID
