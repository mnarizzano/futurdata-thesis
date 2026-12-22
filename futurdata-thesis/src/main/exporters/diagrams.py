"""Shared branch diagrams from already prepared labels; no graph traversal."""

import textwrap
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont


def diagram_bytes(input_name, process_name, output_names):
    height = max(220, 35 + len(output_names) * 105)
    image = Image.new("RGB", (800, height), "#F7F9FC")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype("arial.ttf", 19)
    except OSError:
        font = ImageFont.load_default(size=19)

    def label(name, box):
        text = "\n".join(
            textwrap.wrap(name if len(name) <= 52 else name[:49] + "…", 19)[:3]
        )
        bounds = draw.multiline_textbbox((0, 0), text, font=font, spacing=4)
        width, height_text = bounds[2] - bounds[0], bounds[3] - bounds[1]
        draw.multiline_text(
            ((box[0] + box[2] - width) / 2, (box[1] + box[3] - height_text) / 2),
            text,
            font=font,
            fill="#132238",
            spacing=4,
            align="center",
        )

    center = height / 2
    draw.rounded_rectangle(
        (12, center - 48, 222, center + 48),
        radius=10,
        fill="white",
        outline="#132238",
        width=2,
    )
    draw.polygon(
        [(260, center), (375, center - 65), (490, center), (375, center + 65)],
        fill="#DFF5F4",
        outline="#19A7A0",
        width=2,
    )
    draw.line((222, center, 260, center), fill="#64748B", width=2)
    draw.polygon([(260, center), (250, center - 5), (250, center + 5)], fill="#64748B")
    draw.text((226, center - 26), "OR", font=font, fill="#132238")
    label(input_name, (16, center - 44, 218, center + 44))
    label(process_name, (278, center - 55, 472, center + 55))
    for index, name in enumerate(output_names):
        y = 20 + index * 105
        draw.rounded_rectangle(
            (565, y, 786, y + 86), radius=10, fill="white", outline="#132238", width=2
        )
        draw.line((490, center, 565, y + 43), fill="#64748B", width=2)
        draw.polygon([(565, y + 43), (555, y + 38), (555, y + 48)], fill="#64748B")
        label(name, (570, y + 4, 782, y + 82))
    draw.text((500, max(0, center - 30)), "AND", font=font, fill="#132238")
    data = BytesIO()
    image.save(data, format="PNG")
    return data.getvalue()
