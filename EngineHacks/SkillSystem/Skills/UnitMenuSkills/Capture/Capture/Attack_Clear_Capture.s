@ Unit menu Attack: drop a capture choice left over from backing out of
@ Capture, then run the vanilla Attack effect (0x08021A3C).

.thumb
ldr r3, =0x03004690     @ gActiveUnit
ldr r3, [r3]
ldr r2, [r3, #0x0C]
push {r4}
mov r4, #0x80
lsl r4, r4, #0x17       @ 0x40000000, capturing
bic r2, r4
pop {r4}
str r2, [r3, #0x0C]
ldr r3, =0x08021A3D
bx r3
.ltorg
