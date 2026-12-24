.thumb
.align

@ FE7 map aura: scrolling streaks on BG2, clipped to the rallied units' map
@ sprites through the OBJ window. A native version of the FE8 effect in Src/
@ (which unpacks FE8-only graphics). The graphics are data/fx-template.png.

.macro blh to, reg=r3
    ldr \reg, =\to
    mov lr, \reg
    .short 0xF800
.endm

.equ GetGameClock,         0x08000F14
.equ CopyToPaletteBuffer,  0x08001084
.equ SetBgPosition,        0x08001D8C
.equ EnableBgSyncByMask,   0x08000FFC
.equ PutSprite,            0x08004388
.equ ProcStart,            0x08004494
.equ ProcEnd,              0x08004584
.equ ProcFind,             0x080046A8
.equ ProcForEach,          0x08004794
.equ GetUnitSMSIndex,      0x08017610
.equ GetUnit,              0x08018D0C
.equ SMS_RegisterUsage,    0x08024DEC
.equ gSMSInfoTable,        0x08C99700
.equ gPaletteBuffer,       0x02022860
.equ gBG2TilemapBuffer,    0x02023C60
.equ gCameraX,             0x0202BBC4
.equ gLCDIO,               0x03002870
.equ LCD_DISPCNT,          0x00
.equ LCD_BG2CNT,           0x14
.equ LCD_WINOUT,           0x36
.equ LCD_BLDCNT,           0x3C
.equ LCD_BLDALPHA,         0x44
.equ FX_TILE,              0x2C0
.equ FX_PALETTE,           3
.equ FX_VRAM,              0x06000000 + FX_TILE*0x20
.equ FX_MAP_ENTRY,         (FX_PALETTE << 12) | FX_TILE

@ Proc fields
.equ P_BLEND,   0x2C
.equ P_SPEED,   0x30
.equ P_UNITS,   0x34    @ 16 deployment ids, 0 = end
.equ MAX_UNITS, 16
.equ P_PAL,     0x44    @ saved BG palette 3 (32 bytes)
.equ P_WINOUT,  0x64
.equ P_BLDCNT,  0x66
.equ P_ALPHA,   0x68
.equ P_SAVED,   0x6A    @ bits 0-1 BG2 priority, bit 7 OBJ window was on

.global StartMapAuraFx
.type StartMapAuraFx, %function
.global StartMapAuraFxOn
.type StartMapAuraFxOn, %function
.global EndMapAuraFx
.type EndMapAuraFx, %function
.global IsMapAuraFxActive
.type IsMapAuraFxActive, %function
.global FindMapAuraProc
.type FindMapAuraProc, %function
.global SetMapAuraFxSpeed
.type SetMapAuraFxSpeed, %function
.global SetMapAuraFxBlend
.type SetMapAuraFxBlend, %function
.global SetMapAuraFxPalette
.type SetMapAuraFxPalette, %function
.global AddMapAuraFxUnit
.type AddMapAuraFxUnit, %function
.global MapAuraFx_OnInit
.type MapAuraFx_OnInit, %function
.global MapAuraFx_OnLoop
.type MapAuraFx_OnLoop, %function
.global MapAuraFx_OnEnd
.type MapAuraFx_OnEnd, %function

StartMapAuraFx:
    mov r0, #3              @ proc tree 3
@ r0 = parent proc or tree number
StartMapAuraFxOn:
    push {lr}
    mov r1, r0
    ldr r0, =MapAuraFxProc
    blh ProcStart
    pop {r1}
    bx r1

.ltorg
.align

EndMapAuraFx:
    push {lr}
    ldr r0, =MapAuraFxProc
    ldr r1, =ProcEnd + 1
    blh ProcForEach
    pop {r0}
    bx r0

.ltorg
.align

FindMapAuraProc:
    ldr r0, =MapAuraFxProc
    ldr r3, =ProcFind + 1
    bx r3

IsMapAuraFxActive:
    push {lr}
    bl FindMapAuraProc
    cmp r0, #0
    beq IsMapAuraFxActive_End
    mov r0, #1
IsMapAuraFxActive_End:
    pop {r1}
    bx r1

.ltorg
.align

@ r0 = scroll speed
SetMapAuraFxSpeed:
    push {r4, lr}
    mov r4, r0
    bl FindMapAuraProc
    cmp r0, #0
    beq SetMapAuraFxSpeed_End
    str r4, [r0, #P_SPEED]
SetMapAuraFxSpeed_End:
    pop {r4}
    pop {r0}
    bx r0

@ r0 = blend coefficient, 0..16
SetMapAuraFxBlend:
    push {r4, lr}
    mov r4, r0
    bl FindMapAuraProc
    cmp r0, #0
    beq SetMapAuraFxBlend_End
    str r4, [r0, #P_BLEND]
SetMapAuraFxBlend_End:
    pop {r4}
    pop {r0}
    bx r0

@ r0 = 16-colour palette
SetMapAuraFxPalette:
    push {r4, lr}
    mov r4, r0
    bl FindMapAuraProc
    cmp r0, #0
    beq SetMapAuraFxPalette_End
    mov r0, r4
    mov r1, #(FX_PALETTE * 0x20)
    mov r2, #0x20
    blh CopyToPaletteBuffer
SetMapAuraFxPalette_End:
    pop {r4}
    pop {r0}
    bx r0

.ltorg
.align

@ r0 = unit
AddMapAuraFxUnit:
    push {r4, lr}
    mov r4, r0
    cmp r4, #0
    beq AddMapAuraFxUnit_End
    ldr r0, [r4]
    cmp r0, #0
    beq AddMapAuraFxUnit_End
    bl FindMapAuraProc
    cmp r0, #0
    beq AddMapAuraFxUnit_End
    add r0, #P_UNITS
    mov r1, #0
AddMapAuraFxUnit_Loop:
    ldrb r2, [r0, r1]
    cmp r2, #0
    beq AddMapAuraFxUnit_Store
    add r1, #1
    cmp r1, #MAX_UNITS
    blt AddMapAuraFxUnit_Loop
    b AddMapAuraFxUnit_End
AddMapAuraFxUnit_Store:
    ldrb r2, [r4, #0x0B]
    strb r2, [r0, r1]
AddMapAuraFxUnit_End:
    pop {r4}
    pop {r0}
    bx r0

.ltorg
.align

MapAuraFx_OnInit:
    push {r4-r7, lr}
    mov r4, r0

    mov r0, #4
    str r0, [r4, #P_BLEND]
    mov r0, #8
    str r0, [r4, #P_SPEED]
    mov r0, #0
    mov r1, r4
    add r1, #P_UNITS
    str r0, [r1, #0]
    str r0, [r1, #4]
    str r0, [r1, #8]
    str r0, [r1, #12]

    @ Save what the effect overwrites.
    ldr r0, =gPaletteBuffer + FX_PALETTE * 0x20
    mov r1, r4
    add r1, #P_PAL
    mov r2, #0
SavePalette:
    ldrh r3, [r0, r2]
    strh r3, [r1, r2]
    add r2, #2
    cmp r2, #0x20
    blt SavePalette

    ldr r5, =gLCDIO
    mov r6, r4
    add r6, #P_WINOUT
    mov r1, #LCD_WINOUT
    ldrh r0, [r5, r1]
    strh r0, [r6, #(P_WINOUT - P_WINOUT)]
    mov r1, #LCD_BLDCNT
    ldrh r0, [r5, r1]
    strh r0, [r6, #(P_BLDCNT - P_WINOUT)]
    mov r1, #LCD_BLDALPHA
    ldrh r0, [r5, r1]
    strh r0, [r6, #(P_ALPHA - P_WINOUT)]
    ldrb r0, [r5, #LCD_BG2CNT]
    mov r1, #3
    and r0, r1
    ldrb r2, [r5, #(LCD_DISPCNT + 1)]
    mov r1, #0x80
    and r2, r1
    orr r0, r2
    strb r0, [r6, #(P_SAVED - P_WINOUT)]

    @ Tiles (2x4), then tile them across BG2.
    ldr r0, =MapAuraFxGfxPointer
    ldr r0, [r0]
    ldr r1, =FX_VRAM
    mov r2, #0
CopyTiles:
    ldr r3, [r0, r2]
    str r3, [r1, r2]
    add r2, #4
    mov r3, #0x80
    lsl r3, r3, #1          @ 8 tiles = 0x100 bytes
    cmp r2, r3
    blt CopyTiles

    ldr r0, =gBG2TilemapBuffer
    ldr r1, =FX_MAP_ENTRY
    mov r2, #0              @ y
FillRow:
    mov r3, #0              @ x
FillColumn:
    mov r5, #3
    and r5, r2
    lsl r5, r5, #1
    mov r6, #1
    and r6, r3
    add r5, r5, r6
    add r5, r5, r1
    strh r5, [r0]
    add r0, #2
    add r3, #1
    cmp r3, #32
    blt FillColumn
    add r2, #1
    cmp r2, #32
    blt FillRow
    mov r0, #4
    blh EnableBgSyncByMask

    mov r0, r4
    bl MapAuraFx_OnLoop
    pop {r4-r7}
    pop {r0}
    bx r0

.ltorg
.align

@ r0 = proc. Each frame: registers, scroll and one window sprite per unit.
MapAuraFx_OnLoop:
    push {r4-r7, lr}
    mov r4, r0

    ldr r5, =gLCDIO
    ldrb r0, [r5, #(LCD_DISPCNT + 1)]
    mov r1, #0x80           @ OBJ window
    orr r0, r1
    strb r0, [r5, #(LCD_DISPCNT + 1)]
    ldr r0, =0x3F1B         @ inside: everything; outside: no BG2, no blending
    mov r1, #LCD_WINOUT
    strh r0, [r5, r1]
    ldr r0, =0x1044         @ alpha: BG2 over OBJ
    mov r1, #LCD_BLDCNT
    strh r0, [r5, r1]
    ldr r0, [r4, #P_BLEND]
    mov r1, #LCD_BLDALPHA
    strb r0, [r5, r1]
    mov r0, #16
    mov r1, #(LCD_BLDALPHA + 1)
    strb r0, [r5, r1]
    ldrb r0, [r5, #LCD_BG2CNT]
    mov r1, #3
    bic r0, r1
    mov r1, #1              @ above the sprites (priority 2)
    orr r0, r1
    strb r0, [r5, #LCD_BG2CNT]

    blh GetGameClock
    ldr r1, [r4, #P_SPEED]
    mul r0, r1
    lsr r0, r0, #5
    mov r1, #31
    and r0, r1
    mov r2, r0
    mov r0, #2
    mov r1, #0
    blh SetBgPosition

    mov r5, #0
DrawLoop:
    mov r0, r4
    add r0, #P_UNITS
    ldrb r0, [r0, r5]
    cmp r0, #0
    beq DrawDone
    blh GetUnit
    mov r6, r0

    blh GetUnitSMSIndex
    mov r7, r0              @ SMS id
    blh SMS_RegisterUsage
    add r0, #0x80           @ tile
    push {r0}

    mov r0, #0x7F
    and r7, r0
    lsl r7, r7, #3
    ldr r0, =gSMSInfoTable
    add r0, r0, r7
    ldrh r7, [r0, #2]       @ 0 16x16, 1 16x32, 2 32x32
    lsl r7, r7, #30
    lsr r7, r7, #30

    ldr r2, =gCameraX
    mov r0, #0x10
    ldsb r0, [r6, r0]
    lsl r0, r0, #4
    mov r3, #0
    ldsh r3, [r2, r3]
    sub r0, r0, r3          @ screen x
    mov r1, #0x11
    ldsb r1, [r6, r1]
    lsl r1, r1, #4
    mov r3, #2
    ldsh r3, [r2, r3]
    sub r1, r1, r3          @ screen y
    cmp r7, #2
    bne NotWide
    sub r0, #8
NotWide:
    cmp r7, #0
    beq NotTall
    sub r1, #16
NotTall:
    mov r2, r0              @ skip units scrolled off screen
    add r2, #32
    ldr r3, =272
    cmp r2, r3
    bhi SkipDraw
    mov r2, r1
    add r2, #32
    cmp r2, #192
    bhi SkipDraw

    ldr r2, =0x1FF
    and r0, r2
    mov r2, #0xFF
    and r1, r2
    lsl r7, r7, #3
    adr r2, AuraSprites
    add r2, r2, r7
    ldr r3, [sp]            @ tile
    blh PutSprite, r6
SkipDraw:
    add sp, #4
    add r5, #1
    cmp r5, #MAX_UNITS
    blt DrawLoop
DrawDone:
    pop {r4-r7}
    pop {r0}
    bx r0

.ltorg
.align 2

@ count, attr0 (mode 2 = OBJ window), attr1, attr2
AuraSprites:
    .hword 1, 0x0800, 0x4000, 0     @ 16x16
    .hword 1, 0x8800, 0x8000, 0     @ 16x32
    .hword 1, 0x0800, 0x8000, 0     @ 32x32

MapAuraFx_OnEnd:
    push {r4-r6, lr}
    mov r4, r0

    ldr r5, =gLCDIO
    mov r6, r4
    add r6, #P_WINOUT
    ldrh r0, [r6, #(P_WINOUT - P_WINOUT)]
    mov r1, #LCD_WINOUT
    strh r0, [r5, r1]
    ldrh r0, [r6, #(P_BLDCNT - P_WINOUT)]
    mov r1, #LCD_BLDCNT
    strh r0, [r5, r1]
    ldrh r0, [r6, #(P_ALPHA - P_WINOUT)]
    mov r1, #LCD_BLDALPHA
    strh r0, [r5, r1]
    ldrb r2, [r6, #(P_SAVED - P_WINOUT)]
    ldrb r0, [r5, #LCD_BG2CNT]
    mov r1, #3
    bic r0, r1
    and r1, r2
    orr r0, r1
    strb r0, [r5, #LCD_BG2CNT]
    ldrb r0, [r5, #(LCD_DISPCNT + 1)]
    mov r1, #0x80
    bic r0, r1
    and r1, r2
    orr r0, r1
    strb r0, [r5, #(LCD_DISPCNT + 1)]

    ldr r0, =gBG2TilemapBuffer
    mov r1, #0
    mov r2, #0x80
    lsl r2, r2, #4          @ 0x800 bytes
ClearMap:
    sub r2, #4
    str r1, [r0, r2]
    cmp r2, #0
    bne ClearMap
    mov r0, #4
    blh EnableBgSyncByMask
    mov r0, #2
    mov r1, #0
    mov r2, #0
    blh SetBgPosition

    mov r0, r4
    add r0, #P_PAL
    mov r1, #(FX_PALETTE * 0x20)
    mov r2, #0x20
    blh CopyToPaletteBuffer

    pop {r4-r6}
    pop {r0}
    bx r0

.ltorg
.align
