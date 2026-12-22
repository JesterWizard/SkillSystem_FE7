.thumb
@ Detonate: attack with the attack-type marker set to 17
push {lr}
ldr r2, DetonateMarker
mov r3, #17
strb r3, [r2]
ldr r2, =0x8021a3c
mov lr, r2
.short 0xf800
pop {r1}
bx r1
.align
DetonateMarker:            @1 is rescue, 2 is pair up, 0 is nothing, 3 is lunge, 4 is mercy, 5 is gamble
.long 0x203f101
