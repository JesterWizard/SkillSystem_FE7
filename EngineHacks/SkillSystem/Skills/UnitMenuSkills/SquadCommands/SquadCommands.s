.thumb
.align
.include "../HeroesMoveFE7.inc"

@ GoddessDance: refresh every adjacent ally that has already acted.
@ Stride: Rally Movement on every ally within 3 tiles.
@ Both use action 0x1F; gActionData+0x0D says which one was picked.

.equ SquadActionID, 0x1F
.equ KindDance, 1
.equ KindStride, 2
.equ RallyMovBit, 0x40
.equ CountGrayed, 0
.equ RefreshGrayed, 1
.equ CountAllies, 2
.equ RallyAllies, 3

.global GoddessDanceUsability
.type GoddessDanceUsability, %function
.global GoddessDanceEffect
.type GoddessDanceEffect, %function
.global StrideUsability
.type StrideUsability, %function
.global StrideEffect
.type StrideEffect, %function
.global SquadActionEntry
.type SquadActionEntry, %function
.global SquadDoAction
.type SquadDoAction, %function
.global SquadScan
.type SquadScan, %function
.global SquadLinks

@ r0 = mode, r1 = range around gActiveUnit. Returns how many allies matched.
SquadScan:
	push {r4,r5,r6,r7,lr}
	sub sp,#12
	str r0,[sp,#0]
	str r1,[sp,#4]
	mov r0,#0
	str r0,[sp,#8]
	ldr r4,=gActiveUnit
	ldr r4,[r4]
	ldrb r5,[r4,#0x0B]
	mov r0,#0xC0
	and r5,r0
	add r5,#1               @ first deployment id of the faction
	mov r7,#0x3F
SquadScan_Next:
	mov r0,r5
	blh GetUnit
	mov r6,r0
	cmp r6,#0
	beq SquadScan_Skip
	cmp r6,r4
	beq SquadScan_Skip
	ldr r0,[r6]
	cmp r0,#0
	beq SquadScan_Skip
	ldr r0,[r6,#0x0C]
	mov r1,#0x2C            @ dead, not deployed, rescued
	tst r0,r1
	bne SquadScan_Skip
	ldrb r0,[r6,#0x10]
	ldrb r1,[r4,#0x10]
	sub r0,r0,r1
	bpl SquadScan_DX
	neg r0,r0
SquadScan_DX:
	ldrb r1,[r6,#0x11]
	ldrb r2,[r4,#0x11]
	sub r1,r1,r2
	bpl SquadScan_DY
	neg r1,r1
SquadScan_DY:
	add r0,r0,r1
	ldr r1,[sp,#4]
	cmp r0,r1
	bgt SquadScan_Skip
	ldr r0,[sp,#0]
	cmp r0,#CountAllies
	beq SquadScan_Count
	cmp r0,#RallyAllies
	beq SquadScan_Rally
	ldr r0,[r6,#0x0C]
	mov r1,#0x02            @ grayed: has acted
	tst r0,r1
	beq SquadScan_Skip
	ldr r1,[sp,#0]
	cmp r1,#RefreshGrayed
	bne SquadScan_Count
	ldr r1,=0x00000442      @ unselectable, has moved, AI has moved
	bic r0,r1
	str r0,[r6,#0x0C]
	b SquadScan_Count
SquadScan_Rally:
	mov r0,r6
	mov r1,#RallyMovBit
	blh RallyCommandEffect_apply
SquadScan_Count:
	ldr r0,[sp,#8]
	add r0,#1
	str r0,[sp,#8]
SquadScan_Skip:
	add r5,#1
	sub r7,#1
	bne SquadScan_Next
	ldr r0,[sp,#8]
	add sp,#12
	pop {r4,r5,r6,r7}
	pop {r1}
	bx r1

@ r0 = SquadLinks offset of the skill ID, r1 = count mode, r2 = range
SquadUsability:
	push {r4,r5,r6,lr}
	mov r5,r1
	mov r6,r2
	ldr r4,=gActiveUnit
	ldr r4,[r4]
	ldr r1,[r4,#0x0C]
	mov r2,#0x40
	tst r1,r2
	bne SquadUsability_No
	ldr r2,=SquadLinks
	ldr r1,[r2,r0]
	ldr r3,[r2]
	mov r0,r4
	mov lr,r3
	.short 0xF800
	cmp r0,#0
	beq SquadUsability_No
	mov r0,r5
	mov r1,r6
	bl SquadScan
	cmp r0,#0
	beq SquadUsability_No
	mov r0,#MENU_ENABLED
	b SquadUsability_Ret
SquadUsability_No:
	mov r0,#MENU_HIDDEN
SquadUsability_Ret:
	pop {r4,r5,r6}
	pop {r1}
	bx r1

GoddessDanceUsability:
	push {lr}
	mov r0,#4
	mov r1,#CountGrayed
	mov r2,#1
	bl SquadUsability
	pop {r1}
	bx r1

StrideUsability:
	push {lr}
	mov r0,#8
	mov r1,#CountAllies
	mov r2,#3
	bl SquadUsability
	pop {r1}
	bx r1

GoddessDanceEffect:
	mov r1,#KindDance
	b SquadEffect
StrideEffect:
	mov r1,#KindStride
SquadEffect:
	ldr r2,=gActionData
	mov r0,#SquadActionID
	strb r0,[r2,#0x11]
	strb r1,[r2,#0x0D]
	mov r0,#SELECTION_DONE
	bx lr

SquadActionEntry:
	mov r0,r5
	bl SquadDoAction
	pop {r4,r5}
	pop {r1}
	bx r1

SquadDoAction:
	push {r4,lr}
	ldr r4,=gActiveUnit
	ldr r4,[r4]
	cmp r4,#0
	beq SquadAction_Done
	ldr r0,=gActionData
	ldrb r0,[r0,#0x0D]
	cmp r0,#KindDance
	beq SquadAction_Dance
	mov r0,#RallyAllies
	mov r1,#3
	b SquadAction_Scan
SquadAction_Dance:
	mov r0,#RefreshGrayed
	mov r1,#1
SquadAction_Scan:
	bl SquadScan
	ldr r1,[r4,#0x0C]
	mov r2,#0x40
	orr r1,r2
	str r1,[r4,#0x0C]
	blh RefreshEntityMaps
SquadAction_Done:
	mov r0,#0
	pop {r4}
	pop {r1}
	bx r1

.ltorg
.align 4
@ Filled in by UnitMenuSkills.event:
@ POIN SkillTester
@ WORD GoddessDanceID
@ WORD StrideID
SquadLinks:
