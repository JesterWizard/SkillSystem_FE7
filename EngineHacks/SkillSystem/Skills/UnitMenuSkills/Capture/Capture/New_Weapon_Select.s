@ Attack command weapon list: while capturing, only offer range 1 weapons that
@ have a capturable target.
@
@ FE7: replaces 0x08021BC4-0x08021BCB (ldr r0,[r5]; mov r1,r4;
@ bl CanUnitUseAsWeapon). r4 = item, r5 = &gActiveUnit.
@ Resumes at 0x08021BDA (GetTargetListSize) or 0x08021BEC (not usable).

.thumb
.equ Fill_Capture_Range_Map, Is_Capture_Set+4

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

ldr r0, [r5]
mov r1, r4
blh 0x080161A4          @ CanUnitUseAsWeapon
lsl r0, r0, #24
beq Unusable
ldr r3, Is_Capture_Set
mov lr, r3
ldr r0, [r5]
.short 0xf800
cmp r0, #0
beq Regular
mov r0, r4
blh 0x0801736C          @ GetItemMinRange
cmp r0, #1
bne Unusable
ldr r3, Fill_Capture_Range_Map
mov lr, r3
ldr r0, [r5]
.short 0xf800
b CountTargets
Regular:
ldr r0, [r5]
mov r1, r4
blh 0x08023C58          @ MakeTargetListForWeapon
CountTargets:
ldr r3, =0x08021BDB
bx r3
Unusable:
ldr r3, =0x08021BED
bx r3

.ltorg
.align
Is_Capture_Set:
@POIN Is_Capture_Set
@POIN Fill_Capture_Range_Map
