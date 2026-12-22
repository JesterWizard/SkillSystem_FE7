.thumb
.align

@ LadyBlade: Female units add the weapon's might a second time.
@ Pre-battle loop: r0 = unit whose battle stats we adjust, r1 = its opponent.

.equ LadyBladeID, SkillTester+4
.equ GetItemData, 0x080174AD
.equ ATTACK, 0x5A

push {r4-r7, lr}
mov r4, r0
mov r5, r1

ldr r0, SkillTester
mov lr, r0
mov r0, r4
ldr r1, LadyBladeID
.short 0xf800
cmp r0, #0
beq End

ldr r0, [r4]                @ character
ldr r0, [r0, #0x28]
ldr r1, [r4, #4]            @ class
ldr r1, [r1, #0x28]
orr r0, r1
mov r1, #0x40
lsl r1, r1, #8              @ IsFemale (0x4000)
tst r0, r1
beq End
mov r1, #0x48               @ equipped weapon
ldrh r0, [r4, r1]
mov r1, #0xFF
and r0, r1
cmp r0, #0
beq End
ldr r3, =GetItemData
mov lr, r3
.short 0xf800
ldrb r0, [r0, #0x15]        @ might
mov r1, #ATTACK
ldrh r2, [r4, r1]
add r2, r0
strh r2, [r4, r1]

End:
pop {r4-r7}
pop {r0}
bx r0

.ltorg
.align

SkillTester:
@POIN SkillTester
@WORD LadyBladeID
