.thumb

@ AI Steal+: an enemy thief with Steal+ takes weapons and staves too.
@ FE7's steal AI (0x08038C44) asks two questions about each neighbour:
@   0x080368C0 which slot to take (lowest priority number wins), -1 for none
@   0x0803688C the priority of that item id (0xFF = never)
@ Both are replaced. Without Steal+ they behave as in vanilla: only items on
@ the AI's steal list, in list order. With Steal+ every stealable item counts;
@ listed items still come first, then whatever is worth the most.

.equ gActiveUnit,     0x03004690
.equ ListPointer,     0x080368B8      @ u16 item ids, 0xFFFF ends
.equ ItemTablePointer,0x080174BC
.equ IsItemStealable, 0x08016D38      @ (unit, slot), Rogue_Robbery

.equ StealPlusID, SkillTester+4

.macro blh to
    ldr r3, =\to
    mov lr, r3
    .short 0xf800
.endm

.macro has_steal_plus
    ldr r0, =gActiveUnit
    ldr r0, [r0]
    ldr r1, StealPlusID
    ldr r3, SkillTester
    mov lr, r3
    .short 0xf800
.endm

.global AIStealItemPriority
.type AIStealItemPriority, %function
.global AIStealItemSlot
.type AIStealItemSlot, %function

@ r0 = item id -> position on the list, else -1, or for Steal+ 0x40-0xFE
@ (dearer items get the lower number).
AIStealItemPriority:
    push {r4, lr}
    mov r4, r0
    lsl r4, r4, #16
    lsr r4, r4, #16
    ldr r1, =ListPointer
    ldr r1, [r1]
    ldr r3, =0xFFFF
    mov r0, #0
FindListed:
    ldrh r2, [r1]
    cmp r2, r3
    beq NotListed
    cmp r2, r4
    beq PriorityDone
    add r1, #2
    add r0, #1
    b FindListed
NotListed:
    has_steal_plus
    cmp r0, #0
    bne ByWorth
    mov r0, #1
    neg r0, r0
    b PriorityDone
ByWorth:
    mov r0, #0x24
    mul r0, r4
    ldr r1, =ItemTablePointer
    ldr r1, [r1]
    add r0, r0, r1
    ldrh r1, [r0, #0x1A]        @ price of one use
    ldrb r0, [r0, #0x14]        @ uses
    mul r0, r1
    lsr r0, r0, #6
    cmp r0, #0xBE
    ble Capped
    mov r0, #0xBE
Capped:
    mov r1, #0xFE
    sub r0, r1, r0
PriorityDone:
    pop {r4}
    pop {r1}
    bx r1

@ r0 = unit being robbed -> inventory slot, or -1.
AIStealItemSlot:
    push {r4-r7, lr}
    sub sp, #4
    mov r4, r0
    has_steal_plus
    str r0, [sp]
    cmp r0, #0
    beq Start
    ldr r0, =gActiveUnit        @ with a full inventory the item would be lost
    ldr r0, [r0]
    ldrh r0, [r0, #0x26]
    cmp r0, #0
    bne NoSlot
Start:
    mov r5, #0xFF               @ best slot
    mov r6, #0xFF               @ best priority
    mov r7, #0
Slot:
    lsl r0, r7, #1
    add r0, #0x1E
    ldrh r0, [r4, r0]
    cmp r0, #0
    beq Chosen
    ldr r0, [sp]
    cmp r0, #0
    beq Rank
    mov r0, r4
    mov r1, r7
    blh IsItemStealable
    cmp r0, #0
    beq NextSlot
Rank:
    lsl r0, r7, #1
    add r0, #0x1E
    ldrb r0, [r4, r0]
    bl AIStealItemPriority
    lsl r0, r0, #24
    lsr r0, r0, #24
    cmp r0, r6
    bhi NextSlot
    mov r6, r0
    mov r5, r7
NextSlot:
    add r7, #1
    cmp r7, #4
    ble Slot
Chosen:
    lsl r0, r5, #24
    asr r0, r0, #24
    b SlotDone
NoSlot:
    mov r0, #1
    neg r0, r0
SlotDone:
    add sp, #4
    pop {r4-r7}
    pop {r1}
    bx r1

.ltorg
.align
SkillTester:
@ POIN SkillTester
@ WORD StealPlusID
