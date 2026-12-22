.thumb
.align

@ HighGround: bows and tomes reach 2 further from a fort.
@ Range loop: r0 = unit, r1 = item, r2 = min/max range word (max in the low
@ halfword). Returns the new word. Only called when the unit has the skill.

.equ GetWeaponType, 0x0801725D
.equ gMapTerrain, 0x0202E3E0
.equ Fort, 0x0A

push {r4, lr}
sub sp, #4
str r2, [sp]
mov r4, r0
mov r0, r1
ldr r3, =GetWeaponType
mov lr, r3
.short 0xf800
cmp r0, #3                  @ bow
beq Terrain
cmp r0, #5                  @ anima, light, dark
blt End
cmp r0, #7
bgt End
Terrain:
ldrb r0, [r4, #0x10]        @ x
ldrb r1, [r4, #0x11]        @ y
ldr r2, =gMapTerrain
ldr r2, [r2]
lsl r1, r1, #2
ldr r2, [r2, r1]
ldrb r0, [r2, r0]
cmp r0, #Fort
bne End
mov r1, #2

AddRange:                   @ r1 = bonus, capped at 15
mov r2, sp
ldrh r0, [r2]
add r0, r0, r1
cmp r0, #15
bls Store
mov r0, #15
Store:
strh r0, [r2]
End:
ldr r0, [sp]
add sp, #4
pop {r4}
pop {r1}
bx r1

.ltorg
.align
