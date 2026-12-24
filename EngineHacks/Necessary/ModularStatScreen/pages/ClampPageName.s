.thumb
.align

@ Vanilla 0x08080A6C draws the page title for r0 = page. It only has art and
@ palettes for pages 0-2, so the added fourth page (supports) reuses the
@ "Weapon and Support Level" title.
@ jumpToHack covers 80A6C..80A73; resume at 80A74.

.global ClampPageName
.type ClampPageName, %function
ClampPageName:
	cmp r0, #2
	bls ClampPageName_Ok
	mov r0, #2
ClampPageName_Ok:
	push {r4, r5, lr}
	sub sp, #4
	mov r5, r0
	ldr r0, =0x0200310C
	ldr r3, =0x08080A75
ClampPageName_Resume:
	bx r3

.ltorg
