.thumb
.align

.equ KeenFighterID,SkillTester+4
.equ gBattleData, 0x203A3D8

push {r4-r7,lr}
@ Post-stats loop: r0 = unit whose battle stats we adjust, r1 = its opponent.
mov r4, r0
mov r5, r1

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, KeenFighterID
.short 0xf800
cmp r0, #0
beq   GoBack

@make sure we're in combat (or battle forecast)
ldrb r3, =gBattleData
ldrb r3, [r3]
cmp r3, #4
beq GoBack

mov r1,#0x5E            @short for speed
ldrsh r2,[r4,r1]        @skill holder's attack speed
ldrsh r3,[r5,r1]        @opponent's attack speed
sub r3,r3,r2
cmp r3,#4               @does the opponent double?
blt GoBack

mov r1,#0x5A            @get the attack short
ldrsh r7,[r5,r1]        @load the attack short value for the enemy
mov r1,#0x5C            @now get the defense short
ldrsh r6,[r4,r1]        @load the skill holder's defense value
sub r0,r7,r6            @subtract the skill's holder's defense from the enemy's attack
cmp r0, #0
ble GoBack              @if the difference is less than or equal to 0, (the skill holder's defense is higher) then we have nothing more to do
asr r0,r0,#2            @25% of the incoming damage
add r6,r0               @add this 25% to the skill holder's defense value
strh r6,[r4,r1]         @store the new defense value for the skill holder

GoBack:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD KeenFighterID
