"""Put each recreated figure next to the published one.

Run the figure scripts first. The published figures are downloaded from the
journal's website, so this needs an internet connection. The 2015 figure is left
out, because that paper is not open access.
"""

import io
from urllib.request import Request, urlopen

import matplotlib.pyplot as plt
from PIL import Image

from geodesics.plotting import OUTPUT, use_paper_style

JOURNAL = "https://mdpi-res.com/vision/{0}/article_deploy/html/images/{0}-g{1:03d}.png"


def published(article, figure):
    request = Request(JOURNAL.format(article, figure), headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=60) as reply:
        image = Image.open(io.BytesIO(reply.read())).convert("RGB")
    image.thumbnail((1500, 1800))
    return image


def main():
    use_paper_style()
    pairs = {
        "vision2018_fig5": published("vision-02-00043", 5),
        "vision2018_fig6": published("vision-02-00043", 6),
        "vision2018_fig7": published("vision-02-00043", 7),
        "vision2021_fig4": published("vision-05-00026", 4),
    }
    folder = OUTPUT / "compare"
    folder.mkdir(exist_ok=True)
    for name, original in pairs.items():
        new = Image.open(OUTPUT / f"{name}.png")
        height = 6.5 * max(i.height / i.width for i in (original, new)) + 0.6
        fig, axes = plt.subplots(1, 2, figsize=(13, height), layout="constrained")
        for ax, image, title in zip(axes, (original, new), ("Published (Matlab)", "Python")):
            ax.imshow(image)
            ax.set_title(title)
            ax.axis("off")
            ax.set_anchor("N")
        fig.savefig(folder / f"{name}.png", dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    main()
