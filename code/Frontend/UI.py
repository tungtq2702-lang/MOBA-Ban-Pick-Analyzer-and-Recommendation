import os
import subprocess
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from PIL import Image, ImageOps, ImageTk


FRONTEND_DIRECTORY = Path(__file__).resolve().parent
PROJECT_DIRECTORY = Path(
    getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])
)
BACKEND_DIRECTORY = PROJECT_DIRECTORY / "code" / "Backend"
sys.path.insert(0, str(BACKEND_DIRECTORY))

from app_paths import resource_path

BACKGROUND_PATH = resource_path(
    "assets",
    "background_images",
    "background.png",
)
AOV_LOG_PATH = Path(tempfile.gettempdir()) / "moba-draft-aov.log"
LOGO_PATHS = {
    "aov": resource_path("assets", "logo_images", "AoV_Logo.png"),
    "hok": resource_path("assets", "logo_images", "HoK_Logo.png"),
    "lol": resource_path("assets", "logo_images", "LoL_Logo.png"),
    "mlbb": resource_path("assets", "logo_images", "MLB_Logo.png"),
}
COLORS = {
    "navy": "#031B43",
    "panel": "#05295E",
    "panel_inner": "#041D48",
    "blue": "#078BFF",
    "cyan": "#55DFFF",
    "gold": "#FFD27A",
    "gold_light": "#FFF0C2",
    "white": "#F6F8FF",
    "muted": "#BEDAFF",
}


def remove_logo_background(image):
    rgba_image = image.convert("RGBA")
    pixels = []

    for red, green, blue, _ in rgba_image.getdata():
        warm_color = red >= green >= blue
        warm_strength = red - blue
        warm_alpha = max(0, min(255, round((warm_strength - 12) * 255 / 38)))
        neutral_light = (
            min(red, green, blue) >= 210
            and max(red, green, blue) - min(red, green, blue) <= 40
        )
        alpha = 255 if neutral_light else warm_alpha if warm_color else 0
        pixels.append((red, green, blue, alpha))

    rgba_image.putdata(pixels)
    return rgba_image


def show_arena_of_valor(root):
    launch_options = {
        "cwd": PROJECT_DIRECTORY,
        "stdin": subprocess.DEVNULL,
    }
    if os.name == "nt":
        launch_options["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        launch_options["start_new_session"] = True

    try:
        with AOV_LOG_PATH.open("a", encoding="utf-8") as log_file:
            command = (
                [sys.executable, "--aov"]
                if getattr(sys, "frozen", False)
                else [
                    sys.executable,
                    str(FRONTEND_DIRECTORY / "aov_ui.py"),
                ]
            )
            subprocess.Popen(
                command,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                **launch_options,
            )
    except OSError as error:
        messagebox.showerror(
            "Unable to open Arena of Valor",
            f"The draft assistant could not be started:\n{error}\n\n"
            f"Launch log: {AOV_LOG_PATH}",
            parent=root,
        )
        return

    root.destroy()


def show_coming_soon(game_name):
    messagebox.showinfo(
        "Coming soon",
        f"The {game_name} assistant is not available yet.",
    )


def draw_welcome_screen(canvas, width, height, background_photo, logo_images):
    canvas.delete("all")
    canvas.create_image(0, 0, image=background_photo, anchor="nw")

    scale = min(width / 1440, height / 900)
    center_x = width / 2
    header_y = height * 0.18
    title_size = max(22, int(43 * scale))
    subtitle_size = max(12, int(19 * scale))

    canvas.create_text(
        center_x,
        header_y - 8 * scale,
        text="MOBA DRAFT ANALYSER",
        font=("Georgia", title_size, "bold"),
        fill=COLORS["gold_light"],
        tags=("welcome_title",),
    )
    canvas.create_text(
        center_x,
        header_y + 37 * scale,
        text="AND RECOMMENDATION",
        font=("Georgia", max(16, int(24 * scale)), "bold"),
        fill=COLORS["white"],
    )

    title_width = min(width * 0.72, 890 * scale)
    ornament_y = header_y + 38 * scale
    for direction in (-1, 1):
        start_x = center_x + direction * (title_width / 2)
        end_x = center_x + direction * (title_width / 2 + 72 * scale)
        canvas.create_line(
            start_x,
            ornament_y,
            end_x,
            ornament_y,
            fill=COLORS["gold"],
            width=max(1, int(2 * scale)),
        )
        canvas.create_polygon(
            end_x,
            ornament_y,
            end_x - direction * 7 * scale,
            ornament_y - 5 * scale,
            end_x - direction * 7 * scale,
            ornament_y + 5 * scale,
            fill=COLORS["gold"],
            outline="",
        )

    panel_width = min(width * 0.48, 650 * scale)
    panel_height = min(height * 0.62, 535 * scale)
    panel_left = center_x - panel_width / 2
    panel_top = height * 0.315
    panel_right = center_x + panel_width / 2
    panel_bottom = min(height * 0.97, panel_top + panel_height)
    corner = 31 * scale

    panel_points = [
        panel_left + corner,
        panel_top,
        panel_right - corner,
        panel_top,
        panel_right,
        panel_top + corner,
        panel_right,
        panel_bottom - corner,
        panel_right - corner,
        panel_bottom,
        panel_left + corner,
        panel_bottom,
        panel_left,
        panel_bottom - corner,
        panel_left,
        panel_top + corner,
    ]
    canvas.create_polygon(
        panel_points,
        fill=COLORS["gold"],
        outline=COLORS["gold_light"],
        width=max(1, int(2 * scale)),
    )
    inset = 7 * scale
    inner_points = [
        panel_left + corner + inset,
        panel_top + inset,
        panel_right - corner - inset,
        panel_top + inset,
        panel_right - inset,
        panel_top + corner + inset,
        panel_right - inset,
        panel_bottom - corner - inset,
        panel_right - corner - inset,
        panel_bottom - inset,
        panel_left + corner + inset,
        panel_bottom - inset,
        panel_left + inset,
        panel_bottom - corner - inset,
        panel_left + inset,
        panel_top + corner + inset,
    ]
    canvas.create_polygon(
        inner_points,
        fill=COLORS["panel"],
        outline=COLORS["cyan"],
        width=max(1, int(2 * scale)),
    )

    canvas.create_polygon(
        center_x,
        panel_top - 15 * scale,
        center_x + 17 * scale,
        panel_top + 2 * scale,
        center_x,
        panel_top + 19 * scale,
        center_x - 17 * scale,
        panel_top + 2 * scale,
        fill=COLORS["cyan"],
        outline=COLORS["gold"],
        width=max(1, int(2 * scale)),
    )

    heading_y = panel_top + 52 * scale
    canvas.create_text(
        center_x,
        heading_y,
        text="Choose Game",
        font=("Georgia", max(19, int(31 * scale)), "bold"),
        fill=COLORS["white"],
    )
    canvas.create_line(
        center_x - 130 * scale,
        heading_y + 28 * scale,
        center_x + 130 * scale,
        heading_y + 28 * scale,
        fill=COLORS["gold"],
        width=max(1, int(2 * scale)),
    )
    canvas.create_polygon(
        center_x,
        heading_y + 22 * scale,
        center_x + 6 * scale,
        heading_y + 28 * scale,
        center_x,
        heading_y + 34 * scale,
        center_x - 6 * scale,
        heading_y + 28 * scale,
        fill=COLORS["gold_light"],
        outline="",
    )

    games = (
        ("Arena of Valor", "aov", lambda: show_arena_of_valor(canvas.winfo_toplevel())),
        ("Honor of Kings", "hok", lambda: show_coming_soon("Honor of Kings")),
        ("League of Legends", "lol", lambda: show_coming_soon("League of Legends")),
        (
            "Mobile Legends Bang Bang",
            "mlbb",
            lambda: show_coming_soon("Mobile Legends: Bang Bang"),
        ),
    )
    button_left = panel_left + 38 * scale
    button_right = panel_right - 38 * scale
    button_height = min(73 * scale, (panel_bottom - heading_y - 58 * scale) / 4.35)
    button_gap = 12 * scale
    first_button_y = heading_y + 58 * scale
    arrow_size = 10 * scale

    for index, (label, logo_key, command) in enumerate(games):
        y1 = first_button_y + index * (button_height + button_gap)
        y2 = y1 + button_height
        mid_y = (y1 + y2) / 2
        bevel = min(22 * scale, (button_right - button_left) * 0.08)
        tag = f"game_button_{index}"
        points = [
            button_left + bevel,
            y1,
            button_right - bevel,
            y1,
            button_right,
            mid_y,
            button_right - bevel,
            y2,
            button_left + bevel,
            y2,
            button_left,
            mid_y,
        ]
        button = canvas.create_polygon(
            points,
            fill=COLORS["panel_inner"],
            outline=COLORS["cyan"],
            width=max(2, int(3 * scale)),
            tags=(tag,),
        )
        canvas.create_polygon(
            button_left + bevel,
            y1 + 4 * scale,
            button_right - bevel,
            y1 + 4 * scale,
            button_right - 7 * scale,
            mid_y,
            button_right - bevel,
            y2 - 4 * scale,
            button_left + bevel,
            y2 - 4 * scale,
            button_left + 7 * scale,
            mid_y,
            fill="",
            outline=COLORS["blue"],
            width=max(1, int(1.5 * scale)),
            tags=(tag,),
        )
        emblem_x = button_left + 75 * scale
        logo_size = max(24, int(52 * scale))
        logo_cache_key = (logo_key, logo_size)
        logo_photo = canvas.logo_photos.get(logo_cache_key)
        if logo_photo is None:
            resized_logo = ImageOps.contain(
                logo_images[logo_key],
                (logo_size, logo_size),
                method=Image.Resampling.LANCZOS,
            )
            logo_photo = ImageTk.PhotoImage(resized_logo)
            canvas.logo_photos[logo_cache_key] = logo_photo
        canvas.create_image(
            emblem_x,
            mid_y,
            image=logo_photo,
            tags=(tag,),
        )
        canvas.create_text(
            center_x + 5 * scale,
            mid_y,
            text=label,
            font=("Georgia", max(12, int(19 * scale)), "bold"),
            fill=COLORS["white"],
            tags=(tag,),
        )
        arrow_x = button_right - 43 * scale
        canvas.create_line(
            arrow_x - arrow_size / 2,
            mid_y - arrow_size,
            arrow_x + arrow_size / 2,
            mid_y,
            arrow_x - arrow_size / 2,
            mid_y + arrow_size,
            fill=COLORS["white"],
            width=max(2, int(3 * scale)),
            tags=(tag,),
        )
        canvas.tag_bind(tag, "<Button-1>", lambda _event, action=command: action())
        def set_button_hover(_event, item=button, active=True):
            canvas.itemconfigure(
                item,
                fill="#0754A8" if active else COLORS["panel_inner"],
                outline=COLORS["gold_light"] if active else COLORS["cyan"],
            )
            canvas.configure(cursor="hand2" if active else "")

        canvas.tag_bind(
            tag,
            "<Enter>",
            lambda event, item=button: set_button_hover(event, item, True),
        )
        canvas.tag_bind(
            tag,
            "<Leave>",
            lambda event, item=button: set_button_hover(event, item, False),
        )


def main():
    root = tk.Tk()
    root.title("MOBA Draft Analyser And Recommendation")
    root.state("zoomed")
    canvas = tk.Canvas(root, bd=0, highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    background_image = Image.open(BACKGROUND_PATH)
    logo_images = {
        game: remove_logo_background(Image.open(path))
        for game, path in LOGO_PATHS.items()
    }
    canvas.background_photo = None
    canvas.logo_photos = {}

    def resize_background(event):
        if event.width <= 1 or event.height <= 1:
            return

        resized_image = ImageOps.fit(
            background_image,
            (event.width, event.height),
            method=Image.Resampling.LANCZOS,
        )
        canvas.background_photo = ImageTk.PhotoImage(resized_image)
        draw_welcome_screen(
            canvas,
            event.width,
            event.height,
            canvas.background_photo,
            logo_images,
        )

    canvas.bind("<Configure>", resize_background)
    root.mainloop()


if __name__ == "__main__":
    if "--aov" in sys.argv:
        import aov_ui
    else:
        main()
