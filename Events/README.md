# Maps, dialogue and chapters

`TestChapter/` is a small working chapter for FE7: its own map, units, opening
dialogue, a talk, a house, an armory, a vendor, a rout objective and an ending.

To play it, remove the `//` in front of `#define USE_TEST_MAP` in
`EngineHacks/Config.event`, build, and start a new game. It takes the place of
the Lyn mode prologue and leads into chapter 1. With the line commented out the
ROM's story is unchanged.

| To change | Edit |
|---|---|
| The map | `Maps/TestChapter.tmx` in [Tiled](https://www.mapeditor.org). The build converts it with tmx2ea. |
| Units, talks, houses, shops, win condition | `Events/TestChapter/TestChapter.event` |
| Dialogue, chapter title, objective text | the `Test Chapter` entries at the end of `Text/text_buildfile.txt` |
| Character, class and item stats | the tables in `Tables/` |

## Another chapter

- Copy the TMX and set its `ChapterID`, `MapID` (the map's slot in the asset
  table at `0xC9C9C8`), and `ObjectType`, `PaletteID`, `TileConfig` and `Anims1`
  to match the tileset. The values here are the prologue's.
- A chapter reads its events from the asset slot named at byte `0x78` of its
  chapter data entry (`0xC9A200`, 152 bytes each). Point that slot at your own
  table with `EventPointerTable(slot, label)`.
- The map's terrain comes from the tile you place. In this tileset tile 804 is a
  house, 900 an armory, 836 a vendor and 868 a village.
- The screen is still black when the opening event starts, so open with a
  background (`HIDEMAP`, `BACG`, `FADU`, `SHOWMAP`) as the test chapter does.

The other `.event` files directly in this folder are FE8 leftovers and are not
installed.
