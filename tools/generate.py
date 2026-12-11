"""Generate picture-book assets through the school's Replicate proxy (Nano Banana 2).

Usage:
    python3 tools/generate.py girl_torso girl_arm      # generate these jobs
    python3 tools/generate.py --list                   # show all job names

Images are saved to assets/raw/<name>.png. Run cutout.swift afterwards to remove the white background.
A job can carry a reference image (assets/ref/*.jpg) so the parts match the chosen character.
"""
import base64, json, os, sys, time, urllib.request, concurrent.futures as cf
from pathlib import Path

# the Replicate proxy endpoint to use, e.g. export PROXY_URL=https://.../api/create_n_get
PROXY_URL = os.environ.get("PROXY_URL", "")
MODEL = "google/nano-banana-2"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "raw"

STYLE = (
    "Handmade fabric applique textile art, photographed flat from above. "
    "Every shape is cut from real fabric: felt, cotton gingham, polka dot, vintage floral print, lace, corduroy. "
    "Visible white zigzag machine stitching along every edge, slightly frayed raw edges, soft fabric wrinkles and weave texture. "
    "Naive, childlike, slightly odd proportions; flat, no perspective; tender and whimsical. "
    "Isolated on a pure solid white background, no shadow, no text, no frame."
)
BG_STYLE = (
    "A handmade fabric applique wall hanging used as a picture-book background, photographed straight on, flat, "
    "filling the whole frame edge to edge. Real fabrics with visible zigzag machine stitching on every seam, soft wrinkles "
    "and weave texture. Simple, calm composition with empty space in the middle where characters will be placed later. "
    "No people, no animals, no characters, no text."
)
SAME = ("Use the reference image: keep exactly the same character, the same fabrics, colors, stitching and proportions. ")

def job(prompt, ref=None, ar="1:1", style=STYLE):
    return {"prompt": prompt, "ref": ref, "ar": ar, "style": style}

JOBS = {
    # ---- first tests ----
    "girl": job("A little girl character with an enormous head and a small body, button eyes, navy floral dress."),
    "girl_d": job("A shy, gentle little girl character with a big head and a small body, slightly naive and folk-art like. "
                  "Long dark-brown felt hair with blunt bangs, a pale yellow cotton face, small oval brown felt eyes looking a "
                  "little to the side, short embroidered lashes on the upper lids, rosy cheeks, a small 'o' shaped mouth as if "
                  "she is about to sing, white rounded collar, navy blue vintage floral print dress, red polka-dot shoes. "
                  "Standing, front view, arms at her sides, whole body visible."),
    "bird": job("A small round bird made of blue-and-white gingham cotton, white felt belly and white felt wing, orange felt "
                "triangle beak, one black sewing-button eye, a pink felt cheek, legs embroidered in brown thread. Side view, "
                "facing right, whole body visible and centered."),
    "bell": job("A shiny gold satin bell with white stitched highlights, a red-and-white polka-dot fabric bow on top, a small "
                "round gold clapper visible under the rim. Front view, whole bell visible and centered."),

    # ---- girl D, cut into paper-doll parts ----
    "girl_torso": job(SAME + "Show this girl WITHOUT ARMS and WITHOUT LEGS, like a paper-doll body piece: only her hair, "
                      "head and face, collar and dress. The dress ends at its hem with nothing below it, and nothing sticks out "
                      "at the sides of the dress. Front view, centered.", ref="girl_d.jpg", ar="3:4"),
    "girl_arm": job(SAME + "Show ONLY ONE ARM of this girl as a separate paper-doll piece: her navy floral sleeve and her pale "
                    "yellow felt hand, held perfectly straight and horizontal, the hand on the left end, the shoulder end on the "
                    "right cut straight and slightly rounded. Nothing else in the picture.", ref="girl_d.jpg", ar="16:9"),
    "girl_leg": job(SAME + "Show ONLY ONE LEG of this girl as a separate paper-doll piece: the leg fabric, her sock and her red "
                    "polka-dot strap shoe, perfectly straight and vertical, the shoe at the bottom pointing slightly right, the "
                    "hip end at the top cut straight. Nothing else in the picture.", ref="girl_d.jpg", ar="9:16"),

    # ---- hair as its own piece, so it can swing ----
    "girl_hairback": job(SAME + "Show ONLY HER LONG HAIR as a separate back piece, like a paper-doll part: one single solid "
                         "shape of dark-brown felt, the full outline of her long straight hair from the top of her head down "
                         "past her shoulders, with zigzag stitching along the edge. No face, no bangs, no body, no dress, "
                         "nothing in front of it. Front view, centered.", ref="girl_torso.jpg", ar="3:4"),
    "girl_hairback2": job(SAME + "Show ONLY HER LONG HAIR as a separate back piece, like a paper-doll part: one single solid "
                          "shape of dark-brown felt with the full outline of her long straight hair, from the top of her head "
                          "down to just below her shoulders. The bottom edge is one smooth rounded curve, like the bottom of a "
                          "U. There is NO neck, NO tab and NO extra piece below it. White zigzag stitching runs all the way "
                          "around the whole edge, including the rounded bottom. No face, no bangs, no body. Front view, "
                          "centered.", ref="girl_torso.jpg", ar="3:4"),
    "girl_hairback3": job("A single flat piece of dark-brown felt cut in the shape of a tall arched window: a rounded dome "
                          "on top, straight vertical sides, and a gently rounded bottom edge with soft rounded corners. About "
                          "1.3 times as tall as it is wide. White zigzag machine stitching runs all the way around the edge, "
                          "a few millimetres in from it. Nothing else: no face, no tabs, no extra pieces.", ar="3:4"),
    "girl_hairback4": job("A single flat piece of dark-brown felt shaped like the back of a doll's long straight hair: a "
                          "round dome on top, the sides falling straight down, and the bottom ending in one smooth rounded "
                          "curve. White zigzag machine stitching runs all the way around the edge. One single shape only, "
                          "no neck, no tabs, nothing else.", ar="3:4"),
    "girl_front": job(SAME + "Show this girl with SHORT hair only: keep her face, her bangs and a small cap of hair on top of "
                      "her head, her collar and her dress exactly the same, but REMOVE the long hair that hangs down beside "
                      "her face and shoulders, so her face edges, neck and the sides of the dress are visible. No arms, no "
                      "legs. Front view, centered.", ref="girl_torso.jpg", ar="3:4"),

    # ---- bird, wing separate ----
    "bird_body": job(SAME + "Show this bird WITHOUT ITS WING: the gingham body, white belly, tail, beak, button eye, pink cheek "
                     "and thread legs only. Side view facing right.", ref="bird.jpg"),
    "bird_wing": job(SAME + "Show ONLY THE WHITE FELT WING of this bird as a separate piece, with its zigzag stitched edge, "
                     "the rounded end on the right and the pointed tip on the left. Nothing else.", ref="bird.jpg", ar="16:9"),

    # ---- cute things she sings out (no bugs) ----
    "item_star": job("A single small five-pointed star cut from yellow gingham cotton, centered."),
    "item_heart": job("A single small plump heart cut from pink cotton with tiny white polka dots, centered."),
    "item_bow": job("A single small ribbon bow made of red-and-white polka-dot cotton with a knot in the middle, centered."),
    "item_flower": job("A single small five-petal flower cut from lavender gingham, a yellow button in the middle, centered."),
    "item_note": job("A single music note (an eighth note) cut from black felt with white zigzag stitching, lying directly on the white background, with no fabric patch, square or backing behind it, centered."),
    "item_cloud": job("A single small fluffy cloud cut from white lace fabric, centered."),
    "item_cherry": job("A single pair of red felt cherries with green felt stems and one leaf, centered."),
    "item_sparkle": job("A single four-pointed sparkle cut from pale yellow satin, centered."),

    # ---- page backgrounds (16:9, full frame) ----
    "bg_cover": job("Dark brown cotton covered with small light-blue polka dots; the bottom fifth is a strip of mint green "
                    "cotton joined with a stitched seam.", ar="16:9", style=BG_STYLE),
    "bg_sky": job("A sky of pale blue and white gingham with three or four white lace clouds stitched on; the bottom fifth is a "
                  "strip of green corduroy grass with a stitched seam.", ar="16:9", style=BG_STYLE),
    "bg_run": job("A mint green polka dot sky; in the middle a row of soft rolling hills, each hill cut from a different fabric "
                  "(green gingham, pink floral, yellow polka dot, lavender gingham); the bottom fifth is green corduroy grass "
                  "with a few tiny stitched flowers.", ar="16:9", style=BG_STYLE),
    "bg_room": job("A little girl's bedroom wall: pink wallpaper fabric with thin white stripes and small daisies, one small "
                   "framed fabric picture on the left side of the wall; the bottom fifth is a floor of pale yellow striped "
                   "cotton.", ar="16:9", style=BG_STYLE),
    "bg_night": job("A night sky of deep navy blue cotton with small yellow stars embroidered in running stitch; the bottom "
                    "sixth is a strip of brown corduroy. The fabric fills the entire image edge to edge: no hanging rod, no wall, no frame, no border.", ar="16:9", style=BG_STYLE),
    "bg_quilt": job("A patchwork quilt made of many square patches, every patch a different fabric (gingham, polka dot, floral, "
                    "lace, stripes) in soft pinks, blues, yellows and greens; the bottom fifth is a strip of brown corduroy "
                    "like a little stage.", ar="16:9", style=BG_STYLE),
}


def generate(name):
    j = JOBS[name]
    inp = {"prompt": f"{j['style']}\n\nSubject: {j['prompt']}", "aspect_ratio": j["ar"],
           "resolution": "1K", "output_format": "png"}
    if j["ref"]:
        b64 = base64.b64encode((ROOT / "assets" / "ref" / j["ref"]).read_bytes()).decode()
        inp["image_input"] = [f"data:image/jpeg;base64,{b64}"]
    body = json.dumps({"model": MODEL, "input": inp}).encode()
    req = urllib.request.Request(PROXY_URL, data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    if data.get("error"):
        raise RuntimeError(f"{data['error']} {data.get('details', '')}")
    url = data["output"][0] if isinstance(data["output"], list) else data["output"]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    with urllib.request.urlopen(url, timeout=120) as r:
        path.write_bytes(r.read())
    return f"{name}: saved {path.name} ({time.time() - t0:.0f}s)"


if __name__ == "__main__":
    if not PROXY_URL:
        sys.exit("Set PROXY_URL to your Replicate proxy endpoint first.")
    args = sys.argv[1:]
    if not args or args == ["--list"]:
        print("\n".join(JOBS)); sys.exit()
    with cf.ThreadPoolExecutor(4) as ex:
        futs = {ex.submit(generate, n): n for n in args}
        for f in cf.as_completed(futs):
            try: print(f.result())
            except Exception as e: print(f"{futs[f]}: FAILED {e}")
