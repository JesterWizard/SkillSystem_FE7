.thumb
.syntax unified

@ onInit of the map menu and the unit action menu: blend the window layer
@ (BG1) with the map behind it. Text is on BG0 and stays solid.
@ A child proc keeps it blended while the menu is open, because highlighting
@ Attack resets the blend for the red range squares (BG2). The child ends with
@ its menu.

.equ gDispIo, 0x03002870
.equ SpawnProc, 0x08004494
.equ BLEND, 0x3C42      @ BG1 over BG2, BG3, sprites and backdrop, alpha
.equ EVA, 11
.equ EVB, 4

@ r0 = menu proc
.global SeeThroughMenu
.type SeeThroughMenu, %function
SeeThroughMenu:
    push    {lr}
    adds    r1, r0, #0
    ldr     r0, =SeeThroughProc
    ldr     r3, =SpawnProc
    mov     lr, r3
    .short  0xf800
    bl      KeepBlend
    pop     {r0}
    bx      r0

.global KeepBlend
.type KeepBlend, %function
KeepBlend:
    ldr     r0, =gDispIo + 0x3C
    ldrh    r1, [r0]
    movs    r2, #4              @ range squares showing: join their blend
    tst     r1, r2
    beq     Alone
    movs    r2, #2
    orrs    r1, r2
    strh    r1, [r0]
    bx      lr
Alone:
    ldr     r1, =BLEND
    strh    r1, [r0]
    movs    r1, #EVA
    strb    r1, [r0, #8]
    movs    r1, #EVB
    strb    r1, [r0, #9]
    movs    r1, #0
    strb    r1, [r0, #10]
    bx      lr

.align
.ltorg
SeeThroughProc:
    .short  3, 0                @ repeat every frame
    .word   KeepBlend
    .short  0, 0
    .word   0
