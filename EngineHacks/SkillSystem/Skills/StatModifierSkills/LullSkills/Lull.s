.thumb
.align

@ Pre-battle loop routine: cancel the rallies on the unit being calculated (r0)
@ when its opponent (r1) has the matching Lull skill or Lull Spectrum.
@ Rallies are already part of the unit's stats here, so undo their effect on the
@ battle stats that the vanilla calculations just derived from them.
@ FE7 keeps applied rallies in BWL (see StatGetters/_asm/RallyStat.s), not in
@ the FE8 debuff entry, and each amount is read from the same word the stat
@ getters add.

.equ RALLY_FLAG_STR,  0x01
.equ RALLY_FLAG_SKL,  0x02
.equ RALLY_FLAG_SPD,  0x04
.equ RALLY_FLAG_DEF,  0x08
.equ RALLY_FLAG_RES,  0x10
.equ RALLY_FLAG_LUK,  0x20
.equ RALLY_FLAG_SPEC, 0x80
.equ RALLY_FLAG_MAG,  0x100 @ kept above the BWL byte, merged in below

.equ MAGIC_WEAPON, 0x42     @ magic sword | magic
.equ WEAPON_ATTRIBUTES, 0x4C
.equ ATTACK,  0x5A
.equ DEFENSE, 0x5C
.equ SPEED,   0x5E
.equ HIT,     0x60
.equ AVOID,   0x62
.equ CRIT,    0x66
.equ DODGE,   0x68

@ r0 = amount of this stat's rally to cancel (0 = none)
.macro lull_amount flag, amount, skill
	ldr r0, =\flag
	ldr r1, =\amount
	ldr r2, =\skill
	bl LullAmount
.endm

.global Lull
.type Lull, %function
Lull:
push {r4-r7,r14}
mov r4, r0              @ unit whose battle stats are adjusted
mov r5, r1              @ opponent

bl GetUnitBwlRallyFlags
mov r6, r0
mov r0, r4
bl GetUnitRallyMagFlag
lsl r0, #8
orr r6, r0
cmp r6, #0
beq GoBack              @ not rallied: no skill lookups

ldr r0, =SkillTester
mov r14, r0
mov r0, r5
ldr r1, =LullSpectrumIDLink
ldrb r1, [r1]
.short 0xF800
mov r7, r0              @ opponent has Lull Spectrum

@ Str and Mag both land in Attack; the weapon decides which one counts.
ldr r0, [r4, #WEAPON_ATTRIBUTES]
mov r1, #MAGIC_WEAPON
tst r0, r1
bne MagicAttack
lull_amount RALLY_FLAG_STR, StrRallyAmount_Link, LullStrIDLink
b ApplyAttack
MagicAttack:
lull_amount RALLY_FLAG_MAG, MagRallyAmount_Link, LullMagIDLink
ApplyAttack:
mov r1, #ATTACK
bl Lower

@ Def or Res: the opponent's weapon decides which one is in use.
ldr r0, [r5, #WEAPON_ATTRIBUTES]
mov r1, #MAGIC_WEAPON
tst r0, r1
bne UseRes
lull_amount RALLY_FLAG_DEF, DefRallyAmount_Link, LullDefIDLink
b ApplyDefense
UseRes:
lull_amount RALLY_FLAG_RES, ResRallyAmount_Link, LullResIDLink
ApplyDefense:
mov r1, #DEFENSE
bl Lower

@ Speed: Avoid loses twice whatever Attack Speed actually lost.
lull_amount RALLY_FLAG_SPD, SpdRallyAmount_Link, LullSpdIDLink
mov r1, #SPEED
ldrsh r3, [r4, r1]      @ Attack Speed before
bl Lower
mov r1, #SPEED
ldrsh r0, [r4, r1]
sub r0, r3, r0
lsl r0, #1
mov r1, #AVOID
bl Lower

@ Skill: Hit is skl*2, Crit is skl/2.
lull_amount RALLY_FLAG_SKL, SklRallyAmount_Link, LullSklIDLink
mov r3, r0
lsl r0, #1
mov r1, #HIT
bl Lower
lsr r0, r3, #1
mov r1, #CRIT
bl Lower

@ Luck: Hit is lck/2, Avoid and Dodge are lck.
lull_amount RALLY_FLAG_LUK, LukRallyAmount_Link, LullLckIDLink
mov r3, r0
lsr r0, #1
mov r1, #HIT
bl Lower
mov r0, r3
mov r1, #AVOID
bl Lower
mov r1, #DODGE
bl Lower

GoBack:
pop {r4-r7}
pop {r0}
bx r0

@ in: r0 = rally flag, r1 = &amount, r2 = &skill ID (r5 opponent, r6 flags, r7 has Spectrum)
@ out: r0 = rally bonus on this stat (its own rally + Rally Spectrum) if the
@      opponent may cancel it, else 0
LullAmount:
push {r4,r14}
mov r4, #0
tst r6, r0
beq NoSingleRally
ldr r4, [r1]
NoSingleRally:
                        @ Spectrum adds to every stat
mov r0, #RALLY_FLAG_SPEC
tst r6, r0
beq NoSpectrumRally
ldr r0, =SpecRallyAmount_Link
ldr r0, [r0]
add r4, r0
NoSpectrumRally:
cmp r4, #0
beq AmountDone
cmp r7, #0
bne AmountDone
ldr r0, =SkillTester
mov r14, r0
mov r0, r5
ldrb r1, [r2]
.short 0xF800
cmp r0, #0
bne AmountDone
mov r4, #0
AmountDone:
mov r0, r4
pop {r4}
pop {r1}
bx r1

@ in: r0 = amount, r1 = battle stat offset. Halfword, floored at 0.
@ Only clobbers r2, so r0 and r3 survive the call.
Lower:
cmp r0, #0
beq LowerDone
ldrsh r2, [r4, r1]
sub r2, r2, r0
bpl StoreStat
mov r2, #0
StoreStat:
strh r2, [r4, r1]
LowerDone:
bx r14

.ltorg
.align
