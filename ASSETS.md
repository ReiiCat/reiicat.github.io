# Artwork provenance

The original illustration was supplied by the user as `photo_5829996871567479674_y.jpg` and is preserved at `assets/reiicat-original.jpg`.

Three animation assets were produced using the built-in `image_gen` tool, guided by the supplied illustration. No CLI/API fallback was used. The original source image is unchanged. Generated assets were copied into the project; the website does not load files from the generation cache.

## `assets/room.png`

Final prompt:

> Use case: precise-object-edit. Asset type: background layer for a scroll-animated website. Input image is the edit target. Remove ONLY both foreground cats from this exact dark cozy living-room illustration and reconstruct the obscured sofa, wall, floor and blue rug naturally. Preserve the entire room composition, original wide 2.5:1 framing, navy midnight blue palette, amber glowing cat lamp, shelf plants, paw print art and right cat tower exactly. Keep the rug EMPTY. No characters, no text, no watermarks. Output a clean high-resolution wide background.

## `assets/cats.png`

Generated with `transparent_background: true`. Final prompt:

> Use case: background-extraction. Asset type: transparent sprite sheet for website animation. Input image is the edit target. Extract just BOTH of the exact cartoon tabby cats from the input image. Left: the male gray tabby cat in black suit, white shirt, black tie, black sunglasses. Right: female gray tabby cat in black sunglasses, white chest and striped body. Preserve their identity, drawing style, pose, anatomy, tails, paws, colors and black outlines precisely. Place them as two separate complete full-body figures side by side on a truly TRANSPARENT background, male on LEFT half, female on RIGHT half, each centered in its own half, both feet aligned at the same baseline. Maintain a generous clear gap between the figures and margins so that each can be displayed independently by cropping its half. All original background pixels, rug and shadows must be removed. No floor, room, objects, text or watermark. Wide 3:2 sheet.

## `assets/kiss.png`

Generated with `transparent_background: true`. Final prompt:

> Use case: precise-object-edit. Asset type: transparent illustration for the kiss moment in a scroll animation. Input original scene image is the identity and style reference. Extract and redraw only the SAME two cute sunglasses-wearing gray tabby cartoon cats on a truly TRANSPARENT background, no room or rug. Male LEFT in his black business suit white shirt black tie leans to his RIGHT and presses his puckered mouth to the female cat's LEFT cheek in a clear tender cheek kiss, faces visibly touching. Female RIGHT, gray tabby white chest, black sunglasses, same anatomy, shy smile and small pink blush on her cheek. Keep both full seated bodies, all paws and tails in frame. Match original thick black outline illustrated style and original identity. Couple should occupy middle 75% of canvas width and 75% of height, feet aligned. Landscape 3:2 transparent image. No hearts, floor, background, text or watermark. The kissing contact must be clear.

The site uses CSS positioning and opacity to transition between these generated illustration layers. This is a layered illustrated animation, not a frame-by-frame video.

## Fonts and icons

Inter Tight and Instrument Serif are bundled locally. Their original SIL Open Font License files are included in `assets/fonts/`. Paw, heart, arrow and copy icons are project-native SVG shapes.
