# Bird, Bell, and I

An interactive picture book of the poem *Bird, Bell, and I* by Misuzu Kaneko, made from handmade-looking fabric appliqué pieces.

Each page is one line of the poem, and the reader tries what the "I" tries:

1. **Spread my arms wide** · pull her arms out and flap. She hops a little, then always falls back.
2. **The bird can't run as fast as I** · race the bird. Left foot `F`, right foot `J`, taking turns.
3. **Shake my body** · shake her and you only hear cloth and buttons. Swing the bell and it rings.
4. **The bell doesn't know as many songs** · tap her to sing. Cute felt things float out around her, while the bell only knows one note.
5. **We're all different** · sew a song on the quilt: the bird, the girl and the bell each play their own row.

Open `index.html`, or visit the GitHub Pages site.

## Unstitch, the tool behind it

Unstitch turns one AI-generated character into a fabric paper doll whose parts can move.

- `tools/generate.py` asks an image model (Nano Banana 2 through a Replicate proxy) for a character, then sends that image back as a reference and asks for each moving part on its own: hair, body, arm, leg, wing. Set `PROXY_URL` before running it.
- `tools/cutout.swift` removes the white background from every piece with macOS's built-in subject lifting. `--nocrop` keeps pieces that share a framing aligned.
- `index.html` pins the pieces on joints (shoulders, hips, the crown of the head, the bell's string) and moves them.

Made for *Models in Motion*, Fall 2026.
