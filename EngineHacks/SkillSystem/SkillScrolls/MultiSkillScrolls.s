.thumb
.align

@ FE7 Multi-Skill Scrolls
@ Learned skills live in unit->supports[] (see Internals/addSkill.s):
@   players: 7 slots, others: 6 (keep leader at [6]).

.macro blh to, reg=r3
    ldr \reg, =\to
    mov lr, \reg
    .short 0xF800
.endm

.equ GetUnit,                0x08018D0C
.equ UnitRemoveInvalidItems, 0x08017688
.equ GetItemIndex,           0x080171B4
.equ gActionData,            0x0203A85C
.equ DoItemAction_CommonEnd, 0x0802D235
.equ ApplyItemStatBoost_Resume, 0x0802CD41
.equ UNIT_SUPPORTS,          0x32
.equ ProcStartBlocking,      0x080044F8
.equ LoadUiGraphics,         0x0804A210
.equ StartMenuChild,         0x0804A254
.equ StartHelpBox,           0x0808190C
.equ LoadIconPalettes,       0x08004D2C
.equ DrawIcon,               0x08004E28
.equ Text_SetColorId,        0x08005580
.equ Text_Display,           0x08005590
.equ Text_DrawString,        0x08005718
.equ SetPopupUnit,           0x0800AD1C
.equ SetPopupShort,          0x0800AD28
.equ gBG0TilemapBuffer,      0x02022C60
.equ MENU_ITEM_X,            0x2A
.equ MENU_ITEM_Y,            0x2C
.equ MENU_ITEM_TEXT,         0x34
.equ MENU_ITEM_NUMBER,       0x3C
.equ PROC_PARENT,            0x14
.equ PROC_CHOICE,            0x2C
.equ LEARNED_SKILL_COUNT_PLAYER, 7
.equ LEARNED_SKILL_COUNT_OTHER,  6

.global MultiScrollUsability
.type MultiScrollUsability, %function

.global MultiScrollPrepUsability
.type MultiScrollPrepUsability, %function

.global MultiScrollEffect
.type MultiScrollEffect, %function

.global MultiScrollPrepEffect
.type MultiScrollPrepEffect, %function

.global MultiScrollTargeting
.type MultiScrollTargeting, %function

.global PrepScrollEffectDispatch
.type PrepScrollEffectDispatch, %function


@-----------------------------------------------------------------------------
@ Map usability — FE7 CanUnitUseItem @ 0x08016B68:
@   push {r4,lr}; r3=unit, r2=item; mov pc, handler
@ Handler must pop that {r4,lr} itself (vanilla ends at 0x08016D02).
@ Use is shown when r0!=0; disabled (hidden) when already has skill or full.
@-----------------------------------------------------------------------------
MultiScrollUsability:
    push {r4-r5}
    mov r4, r3
    mov r5, r2

    mov r0, r5
    bl GetScrollSkillId
    mov r1, r0
    mov r0, r4
    blh SkillTester
    cmp r0, #1
    beq UsabilityFalse

    mov r0, #1
    b UsabilityReturn

UsabilityFalse:
    mov r0, #0

UsabilityReturn:
    pop {r4-r5}
    pop {r4}            @ CanUnitUseItem's saved r4
    pop {r1}            @ CanUnitUseItem's lr
    bx r1

.ltorg
.align


@-----------------------------------------------------------------------------
@ Prep usability — FE7 CanUnitUseItemPrepScreen trampoline:
@   r4=item, r5=unit, stack={r4,r5,lr}; handler pops and returns.
@-----------------------------------------------------------------------------
MultiScrollPrepUsability:
    mov r0, r5
    mov r5, r4
    mov r4, r0

    mov r0, r5
    bl GetScrollSkillId
    mov r1, r0
    mov r0, r4
    blh SkillTester
    cmp r0, #1
    beq PrepUse_False

    mov r0, r4
    bl CountLearnedSkills
    mov r1, r0              @ count
    mov r0, r4
    push {r1}
    bl GetLearnedSkillCap
    pop {r1}
    cmp r1, r0              @ count >= cap?
    bge PrepUse_False

    mov r0, #1
    b PrepUse_Return

PrepUse_False:
    mov r0, #0

PrepUse_Return:
    pop {r4-r5}
    pop {r1}
    bx r1

.ltorg
.align


@-----------------------------------------------------------------------------
@ Map effect — DoItemAction mov-pc entry: r4=slot, r5=parent
@-----------------------------------------------------------------------------
MultiScrollEffect:
    push {r4, r6-r7}            @ keep r5 = parent for common end

    ldr r6, =gActionData
    ldr r0, =GetUnit
    mov lr, r0
    ldrb r0, [r6, #0xC]
    .short 0xF800

    ldrb r1, [r6, #0x12]
    mov r6, r0
    mov r4, r1

    mov r2, r6
    add r2, #0x1E
    lsl r1, r4, #1
    add r2, r1
    ldrh r0, [r2]
    bl GetScrollSkillId
    mov r7, r0

    mov r0, r6
    bl CountLearnedSkills
    mov r1, r0
    mov r0, r6
    push {r1}
    bl GetLearnedSkillCap
    pop {r1}
    cmp r1, r0
    blt MultiScrollEffect_Learn

    @ Every slot is taken: ask which skill to forget. The scroll stays in the
    @ inventory until the player has chosen.
    ldr r0, =ForgetSkillProc
    mov r1, r5
    blh ProcStartBlocking
    b MultiScrollEffect_End

MultiScrollEffect_Learn:
    mov r2, r6
    add r2, #0x1E
    lsl r1, r4, #1
    add r2, r1
    mov r0, #0
    strh r0, [r2]
    mov r0, r6
    blh UnitRemoveInvalidItems

    mov r0, r6
    mov r1, r7
    mov r2, r5                  @ parent: blocking CreatePopup (FE8 LearnNewSkill style)
    blh LearnScrollSkill

MultiScrollEffect_End:
    pop {r4, r6-r7}
    ldr r0, =DoItemAction_CommonEnd
    bx r0

.ltorg
.align


@-----------------------------------------------------------------------------
@ Prep effect — r4=unit, r6=item, r7=slot; returns text id
@-----------------------------------------------------------------------------
MultiScrollPrepEffect:
    mov r0, r6
    bl GetScrollSkillId
    mov r1, r0
    mov r0, r4
    blh SkillAdder

    mov r1, r7
    mov r2, r4
    add r2, #0x1E
    lsl r1, r1, #1
    add r2, r1
    mov r0, #0
    strh r0, [r2]
    mov r0, r4
    blh UnitRemoveInvalidItems

    ldr r0, =SkillScrollMessageReturnLink
    ldrh r0, [r0]

    pop {r4-r7}
    pop {r1}
    bx r1

.ltorg
.align


@-----------------------------------------------------------------------------
@ Prep apply entry — replaces ApplyItemStatBoost start (0x2CD28).
@ Vanilla: r0=unit, r1=slot. Sets r4/r6/r7 then Metis/stat-boost path.
@-----------------------------------------------------------------------------
PrepScrollEffectDispatch:
    push {r4-r7, lr}
    mov r4, r0
    mov r7, r1

    lsl r0, r7, #1
    mov r1, r4
    add r1, #0x1E
    add r1, r0
    ldrh r6, [r1]

    mov r0, r6
    blh GetItemIndex
    ldr r1, =SkillScrollIDLink
    ldrb r1, [r1]
    cmp r0, r1
    beq PrepScrollEffectDispatch_Scroll

    mov r5, #0
    ldr r1, =ApplyItemStatBoost_Resume
    bx r1

PrepScrollEffectDispatch_Scroll:
    b MultiScrollPrepEffect

.ltorg
.align


MultiScrollTargeting:
@ FE7 Item Use menu calls 0x08026CD0, which mov-pc's here with:
@   r4=unit, r5=item, stack={r4,r5,lr}
@ Return 1 → Use enabled; 0 → Use grayed.
@ (Byte item+0x1E must also be nonzero or Use is hidden entirely.)
    mov r0, r5
    bl GetScrollSkillId
    mov r1, r0
    mov r0, r4
    blh SkillTester
    cmp r0, #1
    beq TargetingFalse

    mov r0, #1
    b TargetingReturn

TargetingFalse:
    mov r0, #0

TargetingReturn:
    pop {r4-r5}
    pop {r1}
    bx r1

.ltorg
.align


@-----------------------------------------------------------------------------
@ Forget-skill menu. ForgetSkillProc (SkillScrolls.event) runs OpenForgetMenu,
@ waits for the menu, then runs FinishForgetSkill. Rows 0..cap-1 are the learned
@ skills and row cap is the scroll's skill. Picking the last row (the new skill)
@ keeps the current skills and the scroll. Nothing is stored in RAM besides the
@ chosen row in the proc: the unit and scroll are still in gActionData.
@-----------------------------------------------------------------------------
.global OpenForgetMenu
.type OpenForgetMenu, %function
.global ForgetSkillUsability
.type ForgetSkillUsability, %function
.global ForgetSkillDraw
.type ForgetSkillDraw, %function
.global ForgetSkillSelect
.type ForgetSkillSelect, %function
.global ForgetSkillHelp
.type ForgetSkillHelp, %function
.global FinishForgetSkill
.type FinishForgetSkill, %function

@ r0 = proc. Returns 0 so the proc script waits for the menu.
OpenForgetMenu:
    push {r4, lr}
    mov r4, r0
    blh LoadUiGraphics
    mov r0, #4
    blh LoadIconPalettes
    ldr r0, =ForgetSkillMenuDef
    mov r1, r4
    blh StartMenuChild
    mov r0, #0
    pop {r4}
    pop {r1}
    bx r1

.ltorg
.align

@ r0 = def, r1 = row. 1 = shown, 3 = hidden.
ForgetSkillUsability:
    push {r4, lr}
    mov r4, r1
    bl GetScrollUser
    bl GetLearnedSkillCap
    cmp r4, r0
    bgt ForgetSkillUsability_Hidden
    mov r0, #1
    b ForgetSkillUsability_End
ForgetSkillUsability_Hidden:
    mov r0, #3
ForgetSkillUsability_End:
    pop {r4}
    pop {r1}
    bx r1

.ltorg
.align

@ r0 = menu, r1 = menu item. Draws [icon] name; the new skill is green.
ForgetSkillDraw:
    push {r4-r7, lr}
    mov r4, r1

    mov r0, r4
    add r0, #MENU_ITEM_NUMBER
    ldrb r0, [r0]
    bl GetRowSkill
    mov r5, r0              @ skill
    mov r6, r1              @ 1 = the new skill

    mov r0, #MENU_ITEM_Y
    ldsh r0, [r4, r0]
    lsl r0, r0, #5
    mov r1, #MENU_ITEM_X
    ldsh r1, [r4, r1]
    add r0, r1
    lsl r0, r0, #1
    ldr r7, =gBG0TilemapBuffer
    add r7, r0

    mov r0, r7
    mov r1, #0x80
    lsl r1, r1, #1
    orr r1, r5              @ 0x100 | skill = skill icon
    mov r2, #0x80
    lsl r2, r2, #7          @ icon palette 4
    blh DrawIcon

    mov r0, r4
    add r0, #MENU_ITEM_TEXT
    lsl r1, r6, #2          @ colour 0 white, 4 green
    blh Text_SetColorId

    mov r0, r5
    bl ResolveSkillName
    mov r1, r0
    mov r0, r4
    add r0, #MENU_ITEM_TEXT
    blh Text_DrawString

    mov r0, r4
    add r0, #MENU_ITEM_TEXT
    mov r1, r7
    add r1, #4              @ two tiles right of the icon
    blh Text_Display

    pop {r4-r7}
    pop {r0}
    bx r0

.ltorg
.align

@ r0 = menu, r1 = menu item. Closes the menu (end, sound, clear).
ForgetSkillSelect:
    add r1, #MENU_ITEM_NUMBER
    ldrb r1, [r1]
    ldr r0, [r0, #PROC_PARENT]
    str r1, [r0, #PROC_CHOICE]
    mov r0, #0x17
    bx lr

.ltorg
.align

@ R button: skill description box. r0 = menu, r1 = menu item.
ForgetSkillHelp:
    push {r4-r5, lr}
    mov r4, r1
    mov r0, r4
    add r0, #MENU_ITEM_NUMBER
    ldrb r0, [r0]
    bl GetRowSkill
    lsl r0, r0, #1
    ldr r1, =SkillDescTable
    ldrh r2, [r1, r0]
    mov r0, #MENU_ITEM_X
    ldsh r0, [r4, r0]
    lsl r0, r0, #3
    mov r1, #MENU_ITEM_Y
    ldsh r1, [r4, r1]
    lsl r1, r1, #3
    blh StartHelpBox
    pop {r4-r5}
    pop {r0}
    bx r0

.ltorg
.align

@ r0 = proc. Replaces the chosen skill, spends the scroll and shows the popup.
@ Returns 0 to wait for the popup, 1 when nothing was learned.
FinishForgetSkill:
    push {r4-r7, lr}
    mov r4, r0
    bl GetScrollUser
    mov r5, r0              @ unit
    ldr r6, [r4, #PROC_CHOICE]
    bl GetLearnedSkillCap   @ r0 = unit
    cmp r6, r0
    bge FinishForgetSkill_Keep

    mov r0, r5
    bl GetLearnedSkillCap   @ the row after the last slot is the new skill
    bl GetRowSkill
    mov r7, r0              @ new skill

    mov r0, r5
    add r0, #UNIT_SUPPORTS
    strb r7, [r0, r6]

    ldr r0, =gActionData
    ldrb r1, [r0, #0x12]
    lsl r1, r1, #1
    mov r2, r5
    add r2, #0x1E
    mov r0, #0
    strh r0, [r2, r1]
    mov r0, r5
    blh UnitRemoveInvalidItems

    mov r0, r5
    blh SetPopupUnit
    mov r0, r7
    blh SetPopupShort
    mov r0, r4
    bl CallScrollLearnedPopup   @ returns 0
    b FinishForgetSkill_End

FinishForgetSkill_Keep:
    mov r0, #1
FinishForgetSkill_End:
    pop {r4-r7}
    pop {r1}
    bx r1

.ltorg
.align

@ r0 = the unit using the scroll.
GetScrollUser:
    push {lr}
    ldr r0, =gActionData
    ldrb r0, [r0, #0xC]
    blh GetUnit
    pop {r1}
    bx r1

.ltorg
.align

@ r0 = menu row. Returns r0 = skill shown there, r1 = 1 if it is the new skill.
GetRowSkill:
    push {r4-r5, lr}
    mov r4, r0
    bl GetScrollUser
    mov r5, r0
    bl GetLearnedSkillCap
    cmp r4, r0
    bge GetRowSkill_New
    add r5, #UNIT_SUPPORTS
    ldrb r0, [r5, r4]
    mov r1, #0
    b GetRowSkill_End
GetRowSkill_New:
    ldr r0, =gActionData
    ldrb r1, [r0, #0x12]
    lsl r1, r1, #1
    add r5, #0x1E
    ldrh r0, [r5, r1]
    bl GetScrollSkillId
    mov r1, #1
GetRowSkill_End:
    pop {r4-r5}
    pop {r2}
    bx r2

.ltorg
.align


@-----------------------------------------------------------------------------
@ Helpers
@-----------------------------------------------------------------------------
@ r0 = item halfword (ldrsh-safe). r0 = skill id 0-255.
.global GetScrollSkillId
.type GetScrollSkillId, %function
GetScrollSkillId:
    lsr r0, r0, #8
    lsl r0, r0, #24
    lsr r0, r0, #24
GetScrollSkillId_Done:
    bx lr

.ltorg
.align


CountLearnedSkills:
    push {r4-r5, lr}
    mov r4, r0
    bl GetLearnedSkillCap
    mov r5, r0
    add r4, #UNIT_SUPPORTS
    mov r0, #0
    mov r1, #0
CountLoop:
    cmp r1, r5
    bge CountDone
    ldrb r2, [r4, r1]
    cmp r2, #0
    beq CountDone
    cmp r2, #0xFF
    beq CountDone
    add r0, #1
    add r1, #1
    b CountLoop
CountDone:
    pop {r4-r5}
    pop {r1}
    bx r1

.ltorg
.align


GetLearnedSkillCap:
    ldrb r1, [r0, #0x0B]
    mov r2, #0xC0
    and r1, r2
    cmp r1, #0
    bne CapOther
    mov r0, #LEARNED_SKILL_COUNT_PLAYER
    bx lr
CapOther:
    mov r0, #LEARNED_SKILL_COUNT_OTHER
    bx lr

.ltorg
.align
