@ Joined regions keep every merged level's story (tools/levelscripts, 2026-12-05; docs/level-scripts.md).
@
@ A region's object blob gives each hero part a block in ROM (the part's sub table entry + 4; always 0 in the game's
@ own levels):
@   +0 the runtime script table (u16 count, u16 offsets from the table, the scripts), +4 start count n,
@   +8 n starts of 12 bytes: u16 x0, y0, x1, y1 (px, a merged level's rectangle), then the (group, script) pairs it
@      runs when a hero first walks into that rectangle: the level's part 0 and its own first group and start script.
@
@ ls_load (the level load's call of the object loader 0x0800C044, bl at 0x08031A34):
@   - The loader builds the entry, group, path and script tables in a 0x2C00-byte EWRAM buffer ([0x0300324C]). Seven
@     levels' records do not fit, so a region's tables go to the second half of the layer B metatile buffer
@     ([0x03005868] + 0x4000, 0x4000 bytes): a region's maps are read from ROM (tools/bigmap), so that buffer only gets
@     its 4 header bytes, and the menus' VRAM save (0x8032168: 0xC000 bytes into the layer A buffer [0x03005F8C])
@     runs on into its first 0x3FF0 bytes. Any other level gets the game's buffer back.
@   - Scripts are never written to, so the script table pointer 0x03003248 is pointed at the ROM table.
@ ls_frame (the gameplay tick's call of bm_frame, bl at 0x08031ED4): calls bm_frame, then starts each merged level the
@   first time either hero stands in its rectangle (0x0800C4AC(group, script) twice, as the game starts a level).
@ RAM: EWRAM 0x0203FF90 started bits, 0x0203FF94 this level's block (0 = none), 0x0203FF98 the game's own buffer.
    .syntax unified
    .thumb
    .text
    .equ STARTED, 0x0203FF90
    .equ BLOCK,   0x0203FF94
    .equ ORIG,    0x0203FF98
    .equ BIGOFF,  0x4000
    .equ BIGSIZE, 0x4000

    .global ls_load, ls_frame
    .thumb_func
ls_load:                         @ r0 = object blob
    push {r4, r5, r6, lr}
    movs r4, r0
    ldrh r0, [r4]                @ sub table = blob + u16 [blob]
    adds r0, r4, r0
    ldr r1, =0x03003240          @ hero id (the loader picks the part the same way)
    ldrb r1, [r1]
    adds r1, r0, r1
    ldrb r1, [r1, #1]            @ this hero's part
    lsls r1, r1, #3
    adds r0, r0, r1
    adds r0, #0x10               @ part entry (sub + 0xC + 8 * part) + 4, 4-aligned in a region blob
    ldrh r5, [r0]
    ldrh r1, [r0, #2]
    lsls r1, r1, #16
    orrs r5, r1                  @ r5 = this part's block or 0
    ldr r0, =STARTED
    movs r1, #0
    str r1, [r0]
    str r5, [r0, #4]             @ BLOCK
    ldr r6, =0x0300324C
    ldr r2, =0x03005868          @ layer B metatile buffer
    ldr r2, [r2]
    movs r1, #0x40
    lsls r1, r1, #8              @ BIGOFF
    adds r2, r2, r1              @ r2 = the region buffer
    ldr r3, [r6]
    cmp r5, #0
    beq 2f
    cmp r3, r2                   @ a region: keep the game's buffer address, use the big one
    beq 1f
    ldr r1, =ORIG
    str r3, [r1]
    str r2, [r6]
1:  movs r0, r2                  @ clear it all (the loader clears 0x2C00; records' state bytes start at 0)
    movs r1, #0
    ldr r2, =BIGSIZE
    bl mem_set
    b 3f
2:  cmp r3, r2                   @ not a region: the game's buffer back
    bne 3f
    ldr r1, =ORIG
    ldr r1, [r1]
    cmp r1, #0
    beq 3f
    str r1, [r6]
3:  movs r0, r4
    bl obj_load
    cmp r5, #0
    beq 4f
    ldr r0, [r5]                 @ the script table in ROM
    ldr r1, =0x03003248
    str r0, [r1]
4:  pop {r4, r5, r6}
    pop {r0}
    bx r0

    .thumb_func
ls_frame:
    push {r4, r5, r6, r7, lr}
    bl bm_frame
    push {r0}
    ldr r4, =BLOCK
    ldr r4, [r4]
    cmp r4, #0
    beq 9f
    ldr r5, [r4, #4]             @ starts
    adds r4, #8
    movs r6, #0                  @ start index
5:  cmp r6, r5
    bhs 9f
    ldr r0, =STARTED
    ldr r0, [r0]
    lsrs r0, r6
    lsls r0, r0, #31
    bne 8f                       @ already started
    movs r7, #0                  @ player
6:  movs r0, #0xd6
    lsls r0, r0, #1              @ 0x1ac per player
    muls r0, r7, r0
    ldr r1, =0x03003c00
    ldr r0, [r1, r0]             @ hero object
    lsrs r1, r0, #24
    cmp r1, #2
    bne 7f
    adds r0, #0xae
    ldrh r1, [r0]                @ x
    ldrh r2, [r0, #4]            @ y (+0xb2)
    ldrh r3, [r4]
    cmp r1, r3
    blo 7f
    ldrh r3, [r4, #4]
    cmp r1, r3
    bhs 7f
    ldrh r3, [r4, #2]
    cmp r2, r3
    blo 7f
    ldrh r3, [r4, #6]
    cmp r2, r3
    bhs 7f
    ldr r0, =STARTED             @ in: mark it, then start the level
    ldr r1, [r0]
    movs r2, #1
    lsls r2, r6
    orrs r1, r2
    str r1, [r0]
    ldrb r0, [r4, #8]
    ldrb r1, [r4, #9]
    bl start_gs
    ldrb r0, [r4, #10]
    ldrb r1, [r4, #11]
    bl start_gs
    b 8f
7:  adds r7, #1
    cmp r7, #2
    blo 6b
8:  adds r4, #12
    adds r6, #1
    b 5b
9:  pop {r0}
    pop {r4, r5, r6, r7}
    pop {r1}
    bx r1
    .pool
