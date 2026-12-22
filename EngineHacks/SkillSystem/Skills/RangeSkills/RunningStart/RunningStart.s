.thumb
.align

@ RunningStart: +1 bow range per 2 tiles moved this action.
@ Range loop: r0 = unit, r1 = item, r2 = min/max range word (max in the low
@ halfword). Returns the new word. Only called when the unit has the skill.

.equ GetWeaponType, 0x0801725D
.equ gActionData, 0x0203A85C

push {r4, lr}
sub sp, #4
str r2, [sp]
mov r4, r0
mov r0, r1
ldr r3, =GetWeaponType
mov lr, r3
.short 0xf800
cmp r0, #3                  @ bow
bne End
ldr r2, =gActionData
ldrb r0, [r2, #0x0C]        @ acting unit
ldrb r1, [r4, #0x0B]
cmp r0, r1
bne End
ldrb r1, [r2, #0x10]        @ tiles moved
lsr r1, r1, #1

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
