"""Each red bust cutout (media/redBust/v2/cutout/<name>_square.png, background removed with rembg birefnet-portrait)
to a textured .glb through the free TRELLIS.2 Hugging Face space (microsoft/TRELLIS.2), for 3D lighting in EffectCraft
(matt, 2026-12-02).

    python tools/red_bust_glb.py [name ...]      (no names = every cutout without a .glb yet)

Writes media/redBust/v2/glb/<name>.glb. Set HF_TOKEN to run under a signed-in Hugging Face account's quota.
"""
import os, shutil, sys
from pathlib import Path
from gradio_client import Client, handle_file

HERE = Path(__file__).resolve().parent.parent
CUT = HERE / "media" / "redBust" / "v2" / "cutout"
OUT = HERE / "media" / "redBust" / "v2" / "glb"


def one(client, name):
    client.predict(api_name="/start_session")
    img = client.predict(handle_file(str(CUT / f"{name}_square.png")), api_name="/preprocess_image")
    client.predict(handle_file(img) if isinstance(img, str) else img, 0, "1024", api_name="/image_to_3d")
    glb, dl = client.predict(300000, 2048, api_name="/extract_glb")
    src = dl if isinstance(dl, str) and dl.endswith(".glb") else glb
    shutil.copy(src, OUT / f"{name}.glb")
    print(f"{name}: saved glb/{name}.glb ({os.path.getsize(OUT / f'{name}.glb') // 1024} KB)", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or sorted(p.name[:-11] for p in CUT.glob("*_square.png") if not (OUT / f"{p.name[:-11]}.glb").exists())
    client = Client("microsoft/TRELLIS.2", token=os.environ.get("HF_TOKEN"), verbose=False)
    for n in names:
        try:
            one(client, n)
        except Exception as e:
            print(f"{n}: failed: {type(e).__name__}: {str(e)[:400]}", flush=True)
            if "quota" in str(e).lower() or "exceeded" in str(e).lower():
                break
