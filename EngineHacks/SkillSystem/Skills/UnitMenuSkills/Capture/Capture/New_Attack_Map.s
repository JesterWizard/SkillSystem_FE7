@ Attack command after picking a weapon: while capturing, list only adjacent
@ capturable targets.
@
@ FE7: replaces 0x08021C0C-0x08021C13 (bl ClearBG0BG1; ldr r0,[r4];
@ ldrh r1,[r0,#0x1E]). r4 = &gActiveUnit.
@ Resumes at 0x08021C14 (MakeTargetListForWeapon) or 0x08021C18 (list built).

.thumb
.equ Fill_Capture_Range_Map, Is_Capture_Set+4

.macro blh to, reg=r3
  ldr \reg, =\to
  mov lr, \reg
  .short 0xf800
.endm

blh 0x0804A040          @ ClearBG0BG1
ldr r3, Is_Capture_Set
mov lr, r3
ldr r0, [r4]
.short 0xf800
cmp r0, #0
beq Regular
ldr r3, Fill_Capture_Range_Map
mov lr, r3
ldr r0, [r4]
.short 0xf800
ldr r3, =0x08021C19
bx r3
Regular:
ldr r0, [r4]
ldrh r1, [r0, #0x1E]
ldr r3, =0x08021C15
bx r3

.ltorg
.align
Is_Capture_Set:
@POIN Is_Capture_Set
@POIN Fill_Capture_Range_Map
