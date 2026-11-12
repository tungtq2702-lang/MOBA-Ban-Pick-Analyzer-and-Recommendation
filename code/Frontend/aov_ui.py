import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import os
import sys
from pathlib import Path

from PIL import Image, ImageTk, ImageOps

PROJECT_DIRECTORY = Path(
    getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])
)
CODE_DIRECTORY = PROJECT_DIRECTORY / "code"
for import_directory in (
    CODE_DIRECTORY / "Backend",
    CODE_DIRECTORY / "Create & Develop Database",
):
    sys.path.insert(0, str(import_directory))

from app_paths import database_path, resource_path
from recommendation import (
    get_draft_position,
    get_hero_tier,
    recommend_heroes_with_prediction,
    get_recommendation_reasons,
)
from matches_input import get_hero_id

DATABASE_PATH = database_path()
HERO_IMAGE_FOLDER = resource_path("assets", "hero_images")
COLORS = {
    "background": "#06162F",
    "panel": "#082653",
    "panel_light": "#0B3264",
    "panel_dark": "#041A3A",
    "blue": "#17B7FF",
    "blue_light": "#8BE3FF",
    "red": "#FF4778",
    "red_light": "#FF9BB5",
    "gold": "#FFD27A",
    "text": "#F3F8FF",
    "muted": "#B4CAE5",
}

connection = sqlite3.connect(DATABASE_PATH)
cursor = connection.cursor()

def get_all_heroes():
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()
    
    cursor.execute("""SELECT HeroID, HeroName FROM Heroes_Table ORDER BY HeroName""")
    heroes = cursor.fetchall()
    
    connection.close()
    
    return heroes

def update_hero_list():
    available_hero_names = []
    
    for hero_id, hero_name in all_heroes:
        if hero_id not in drafted_hero_ids:
            available_hero_names.append(hero_name)
    
    current_side, current_action = get_draft_position(
        mode_combobox.get(), 
        current_draft
    )

    if current_action == "Ban":
        available_hero_names.insert(0, "No Ban")        
    
    hero_combobox["values"] = available_hero_names
    hero_combobox.set("")
    
def confirm_draft():
    mode = mode_combobox.get()
    my_side = side_combobox.get()
    
    current_side, current_action = get_draft_position(mode, current_draft)
    
    hero_name = hero_combobox.get()
    
    if current_action == "Ban" and hero_name == "No Ban":
        current_draft.append(None)
        draft_history.append((None, current_side, current_action, my_side))
        
        clear_recommendations()
        update_draft_board()
        update_hero_list()
        
        next_side, next_action = get_draft_position(mode, current_draft)
        
        draft_action_label.config(
            text=f"{next_side} {next_action}"
        )
        
        return

    hero_id = get_hero_id(cursor, hero_name)
    
    if hero_id is None:
        return
    
    if hero_id in drafted_hero_ids:
        return
    
    if current_action == "Pick":
        if current_side == my_side:
            ally_picks.append(hero_id)
        else:
            enemy_picks.append(hero_id)
    else:
        if current_side == my_side:
            ally_bans.append(hero_id)
        else:
            enemy_bans.append(hero_id)
    
    current_draft.append(hero_name)
    drafted_hero_ids.append(hero_id)
    draft_history.append((hero_id, current_side, current_action, my_side))
    
    clear_recommendations()
    update_draft_board()
    update_hero_list()
    
    next_side, next_action = get_draft_position(mode, current_draft)
    
    draft_action_label.config(
        text=f"{next_side} {next_action}"
    )

def enter_confirm(event):
    confirm_draft()

def clear_recommendations():
    global recommendations_displayed

    for widget in recommendation_list_frame.winfo_children():
        widget.destroy()

    recommendation_canvas.configure(scrollregion=(0, 0, 0, 0))
    recommendations_displayed = False

def undo_last_draft_action():
    if recommendations_displayed:
        clear_recommendations()
        return

    if not current_draft:
        return

    hero_id, side, action, my_side = draft_history.pop()
    current_draft.pop()

    if hero_id is not None:
        drafted_hero_ids.remove(hero_id)
        target_list = {
            ("Blue", "Pick", "Blue"): ally_picks,
            ("Blue", "Pick", "Red"): enemy_picks,
            ("Red", "Pick", "Blue"): enemy_picks,
            ("Red", "Pick", "Red"): ally_picks,
            ("Blue", "Ban", "Blue"): ally_bans,
            ("Blue", "Ban", "Red"): enemy_bans,
            ("Red", "Ban", "Blue"): enemy_bans,
            ("Red", "Ban", "Red"): ally_bans,
        }[(side, action, my_side)]
        target_list.remove(hero_id)

    clear_recommendations()
    update_draft_board()
    update_hero_list()
    next_side, next_action = get_draft_position(mode_combobox.get(), current_draft)
    draft_action_label.config(text=f"{next_side} {next_action}")

def reset_draft():
    if current_draft and not messagebox.askyesno(
        "Reset Draft",
        "Clear all picks and bans from the current draft?",
    ):
        return

    current_draft.clear()
    drafted_hero_ids.clear()
    ally_picks.clear()
    enemy_picks.clear()
    ally_bans.clear()
    enemy_bans.clear()
    draft_history.clear()
    clear_recommendations()
    update_draft_board()
    update_hero_list()
    next_side, next_action = get_draft_position(mode_combobox.get(), current_draft)
    draft_action_label.config(text=f"{next_side} {next_action}")

def analyze_draft():
    mode = mode_combobox.get()
    my_side = side_combobox.get()
    my_lane = lane_combobox.get()
    
    recommendations = recommend_heroes_with_prediction(
        mode,
        current_draft,
        ally_picks,
        enemy_picks,
        drafted_hero_ids,
        my_lane,
        cursor,
        my_side,
    )
    
    clear_recommendations()
        
    header_frame = tk.Frame(
        recommendation_list_frame,
        bg=COLORS["panel_light"]
    )
    
    header_frame.pack(
        fill="x", 
        pady=(0,5)
    )
    
    tk.Label(
        header_frame, 
        text="#", 
        font=("Arial", 11, "bold"), 
        width=4,
        bg=COLORS["panel_light"],
        fg=COLORS["gold"]
    ).pack(side="left")
    
    tk.Label(
        header_frame, 
        text="Hero", 
        font=("Arial", 11, "bold"), 
        width=20, 
        anchor="w",
        bg=COLORS["panel_light"],
        fg=COLORS["gold"]
    ).pack(side="left")
    
    tk.Label(
        header_frame, 
        text="Score", 
        font=("Arial", 11, "bold"), 
        width=10, 
        anchor="e",
        bg=COLORS["panel_light"],
        fg=COLORS["gold"]
    ).pack(side="left")
    
    for index, (hero_id, hero_name, score, current_score, future_score, current_data, future_data) in enumerate(recommendations, start=1):
        reasoning = get_recommendation_reasons(hero_name, current_data, future_data)
        
        if not reasoning:
            reasoning.append((0, "Limited historical draft evidence for this recommendation."))
        
        recommendation_card = tk.Frame(
            recommendation_list_frame, 
            relief="solid", 
            borderwidth=1, 
            padx=10, 
            pady=8,
            bg=COLORS["panel_dark"],
            highlightbackground=COLORS["blue"],
            highlightthickness=1
        )
        
        recommendation_card.pack(
            fill="x", 
            pady=5, 
            padx=5
        )
        
        top_frame = tk.Frame(recommendation_card, bg=COLORS["panel_dark"])
        
        top_frame.pack(fill="x")
        
        rank_label = tk.Label(
            top_frame, 
            text=f"#{index}", 
            font=("Arial", 14, "bold"), 
            width=4,
            bg=COLORS["panel_dark"],
            fg=COLORS["gold"]
        )
        rank_label.pack(side="left")
        
        hero_image = load_hero_image(
            hero_id, 
            size=(55, 75)
        )
        
        if hero_image is not None:
            image_label = tk.Label(
                top_frame, 
                image=hero_image, 
                bd=0,
                bg=COLORS["panel_dark"]
            )
            
            image_label.pack(
                side="left", 
                padx=(5, 10)
            )
            
            image_label.image = hero_image
        
        hero_info_frame = tk.Frame(top_frame, bg=COLORS["panel_dark"])
        
        hero_info_frame.pack(
            side="left", 
            fill="x", 
            expand=True
        )
        
        hero_title_frame = tk.Frame(hero_info_frame, bg=COLORS["panel_dark"])
        hero_title_frame.pack(anchor="w")

        hero_label = tk.Label(
            hero_title_frame,
            text=hero_name, 
            font=("Arial", 14, "bold"), 
            bg=COLORS["panel_dark"],
            fg=COLORS["text"]
        )
        hero_label.pack(side="left")

        hero_tier = get_hero_tier(hero_id)
        if hero_tier is not None:
            tier_colors = (
                COLORS["gold"],
                COLORS["blue_light"],
                COLORS["muted"],
                COLORS["text"],
                COLORS["muted"],
            )
            tier_label = tk.Label(
                hero_title_frame,
                text=f"Tier {hero_tier}",
                font=("Arial", 9, "bold"),
                bg=COLORS["panel_light"],
                fg=tier_colors[hero_tier],
                padx=5,
                pady=1,
            )
            tier_label.pack(side="left", padx=(8, 0))
        
        category_label = tk.Label(
            hero_info_frame, 
            text="Recommended Pick", 
            font=("Arial", 10), 
            anchor="w",
            bg=COLORS["panel_dark"],
            fg=COLORS["blue_light"]
        )
        
        category_label.pack(anchor="w")
        
        score_label = tk.Label(
            top_frame, 
            text=f"{score}", 
            font=("Arial", 16, "bold"), 
            width=7, 
            anchor="e",
            bg=COLORS["panel_dark"],
            fg=COLORS["gold"]
        )
        score_label.pack(side="right")
        
        reasoning_frame = tk.Frame(recommendation_card, bg=COLORS["panel_dark"])
        
        reasoning_frame.pack(
            fill="x", 
            pady=(8, 0)
        )
        
        for score, reason in reasoning:
            reasoning_label = tk.Label(
                reasoning_frame, 
                text="• " + reason, 
                font=("Arial", 10), 
                anchor="w", 
                justify="left", 
                wraplength=430,
                bg=COLORS["panel_dark"],
                fg=COLORS["muted"]
            )
            
            reasoning_label.pack(
                anchor="w", 
                pady=1
            )

    global recommendations_displayed
    recommendations_displayed = True

def get_hero_image_path(hero_id):
    for filename in os.listdir(HERO_IMAGE_FOLDER):
        if filename.startswith(f"{hero_id}."):
            return os.path.join(
                HERO_IMAGE_FOLDER, 
                filename
            )
    
    return None

def load_hero_image(hero_id, size=(80, 105), is_ban=False):
    image_path = get_hero_image_path(hero_id)
    
    if image_path is None:
        return None

    image = Image.open(image_path).convert("RGB")
    image = ImageOps.fit(image, size, method=Image.Resampling.LANCZOS)

    if is_ban and hero_id != 0:
        image = ImageOps.grayscale(image).convert("RGB")
    
    return ImageTk.PhotoImage(image)
        
def create_draft_slot(parent_frame, hero_id=None, hero_name=None, is_ban=False):
    is_blue_team = parent_frame in (blue_bans_frame, blue_picks_frame)
    accent = COLORS["blue"] if is_blue_team else COLORS["red"]
    slot_background = COLORS["panel_dark"] if is_blue_team else "#281B3B"

    slot_frame = tk.Frame(
        parent_frame,
        width=68,
        height=112,
        bg=slot_background,
        highlightbackground=accent,
        highlightcolor=accent,
        highlightthickness=1,
        relief="solid",
        borderwidth=1
    )

    slot_frame.pack(
        side="left",
        padx=3
    )

    slot_frame.pack_propagate(False)

    if hero_id is not None:

        hero_image = load_hero_image(
            hero_id,
            size=(66, 84),
            is_ban=is_ban
        )

        if hero_image is not None:

            image_label = tk.Label(
                slot_frame,
                image=hero_image,
                bd=0,
                bg=slot_background
            )

            image_label.pack(
                side="top"
            )

            image_label.image = hero_image

        name_frame = tk.Frame(
            slot_frame,
            height=26,
            bg=COLORS["panel_dark"]
        )

        name_frame.pack(
            side="bottom",
            fill="x"
        )

        name_frame.pack_propagate(False)

        name_label = tk.Label(
            name_frame,
            text=hero_name,
            font=("Arial", 8, "bold"),
            bg=COLORS["panel_dark"],
            fg=COLORS["text"],
            wraplength=64,
            justify="center"
        )

        name_label.pack(
            fill="both",
            expand=True
        )

    else:

        empty_label = tk.Label(
            slot_frame,
            text="",
            bg=slot_background
        )

        empty_label.pack(
            fill="both",
            expand=True
        )
           
def update_draft_board():

    for widget in blue_bans_frame.winfo_children():
        widget.destroy()

    for widget in blue_picks_frame.winfo_children():
        widget.destroy()

    for widget in red_bans_frame.winfo_children():
        widget.destroy()

    for widget in red_picks_frame.winfo_children():
        widget.destroy()


    mode = mode_combobox.get()

    blue_bans = []
    blue_picks = []
    red_bans = []
    red_picks = []


    for index, hero_name in enumerate(current_draft):

        side, action = get_draft_position(
            mode,
            current_draft[:index]
        )

        if side == "Blue":

            if action == "Ban":
                blue_bans.append(hero_name)
            else:
                blue_picks.append(hero_name)

        else:

            if action == "Ban":
                red_bans.append(hero_name)
            else:
                red_picks.append(hero_name)


    for hero_name in blue_bans:
        if hero_name is None:
            create_draft_slot(
                blue_bans_frame,
                0,
                "No Ban", 
                True
            )
        else:
            hero_id = get_hero_id(cursor, hero_name)
    
            create_draft_slot(
                blue_bans_frame,
                hero_id,
                hero_name, 
                True
            )

    for _ in range(5 - len(blue_bans)):
        create_draft_slot(blue_bans_frame)


    for hero_name in blue_picks:
        hero_id = get_hero_id(cursor, hero_name)

        create_draft_slot(
            blue_picks_frame,
            hero_id,
            hero_name, 
            False
        )

    for _ in range(5 - len(blue_picks)):
        create_draft_slot(blue_picks_frame)
    
    for _ in range(5 - len(red_bans)):
        create_draft_slot(red_bans_frame)

    for hero_name in reversed(red_bans):
        if hero_name is None:
            create_draft_slot(
                red_bans_frame,
                0,
                "No Ban", 
                True
            )
        else:
            hero_id = get_hero_id(cursor, hero_name)
    
            create_draft_slot(
                red_bans_frame,
                hero_id,
                hero_name, 
                True
            )

    for _ in range(5 - len(red_picks)):
        create_draft_slot(red_picks_frame)

    for hero_name in reversed(red_picks):
        hero_id = get_hero_id(cursor, hero_name)

        create_draft_slot(
            red_picks_frame,
            hero_id,
            hero_name, 
            False
        )

#Create window + Scroller
window = tk.Tk()
window.configure(bg=COLORS["background"])

window.bind("<Return>", enter_confirm)

style = ttk.Style(window)
style.theme_use("clam")
style.configure(
    "Draft.TCombobox",
    fieldbackground=COLORS["panel_dark"],
    background=COLORS["panel_light"],
    foreground=COLORS["text"],
    arrowcolor=COLORS["blue_light"],
    bordercolor=COLORS["blue"],
    lightcolor=COLORS["blue"],
    darkcolor=COLORS["panel_dark"],
    padding=7,
)
style.map(
    "Draft.TCombobox",
    fieldbackground=[("readonly", COLORS["panel_dark"])],
    foreground=[("readonly", COLORS["text"])],
    selectbackground=[("readonly", COLORS["panel_dark"])],
    selectforeground=[("readonly", COLORS["text"])],
)

background_frame = tk.Frame(window, bg=COLORS["background"])
background_frame.pack(fill="both", expand=True)

canvas = tk.Canvas(
    background_frame,
    bg=COLORS["background"],
    highlightthickness=0,
    borderwidth=0
)

canvas.pack(
    side="left",
    fill="both", 
    expand=True
)

scrollbar = tk.Scrollbar(
    background_frame, 
    orient="vertical", 
    command=canvas.yview,
    bg=COLORS["panel"],
    troughcolor=COLORS["background"],
    activebackground=COLORS["blue"]
)

main_frame = tk.Frame(canvas, bg=COLORS["background"])

main_frame.bind(
    "<Configure>", 
    lambda event: canvas.configure(
        scrollregion=canvas.bbox("all")
    )
)

main_window_id = canvas.create_window(
    (0, 0), 
    window=main_frame, 
    anchor="nw"
)

background_image = Image.open(
    resource_path("assets", "background_images", "background.png")
)

background_label = tk.Label(
    main_frame,
    bd=0
)

background_label.place(
    x=0,
    y=0,
    relwidth=1,
    relheight=1
)

background_label.lower()


def resize_background(event):

    width = event.width
    height = event.height

    if width <= 1 or height <= 1:
        return

    resized_image = ImageOps.fit(
        background_image,
        (width, height),
        method=Image.Resampling.LANCZOS
    )

    background_photo = ImageTk.PhotoImage(
        resized_image
    )

    background_label.config(
        image=background_photo
    )

    background_label.image = background_photo


def on_main_frame_configure(event):
    resize_background(event)
    canvas.configure(
        scrollregion=canvas.bbox("all")
    )

def on_canvas_configure(event):
    canvas.itemconfigure(main_window_id, width=event.width)


main_frame.bind(
    "<Configure>",
    on_main_frame_configure
)
canvas.bind("<Configure>", on_canvas_configure)

canvas.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(
    side="right",
    fill="y"
)

window.title("Arena of Valor Draft Assistant")
window.state("zoomed")
window.geometry("1440x900")

#Add title
title_frame = tk.Frame(
    main_frame,
    bg=COLORS["background"],
    highlightbackground=COLORS["gold"],
    highlightcolor=COLORS["gold"],
    highlightthickness=1
)
title_frame.pack(pady=(24, 18), ipadx=14, ipady=5)

title_label = tk.Label(
    title_frame,
    text="Arena of Valor Draft Assistant", 
    font=("Arial", 30, "bold"),
    bg=COLORS["background"],
    fg=COLORS["gold"]
)

title_label.pack()

mode_label = tk.Label(
    main_frame, 
    text="Mode:"
)

# Draft Settings
settings_frame = tk.Frame(main_frame, relief="flat", borderwidth=0)
settings_frame.configure(
    bg=COLORS["panel"],
    highlightbackground=COLORS["blue"],
    highlightthickness=2
)
settings_frame.pack(pady=12, ipadx=14, ipady=5)

settings_title = tk.Label(
    settings_frame,
    text="Draft Settings",
    font=("Arial", 16, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["text"]
)
settings_title.pack(pady=(8, 5))

settings_inputs_frame = tk.Frame(settings_frame, bg=COLORS["panel"])
settings_inputs_frame.pack(pady=(0, 10))

# Mode
mode_frame = tk.Frame(settings_inputs_frame, bg=COLORS["panel"])
mode_frame.pack(side="left", padx=15)

mode_label = tk.Label(
    mode_frame,
    text="Mode",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["muted"]
)
mode_label.pack()

mode_combobox = ttk.Combobox(
    mode_frame,
    values=["Ranking", "Tournament"],
    state="readonly",
    width=16,
    style="Draft.TCombobox"
)
mode_combobox.pack()
mode_combobox.set("Ranking")


# Side
side_frame = tk.Frame(settings_inputs_frame, bg=COLORS["panel"])
side_frame.pack(side="left", padx=15)

side_label = tk.Label(
    side_frame,
    text="Your Side",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["muted"]
)
side_label.pack()

side_combobox = ttk.Combobox(
    side_frame,
    values=["Blue", "Red"],
    state="readonly",
    width=16,
    style="Draft.TCombobox"
)
side_combobox.pack()
side_combobox.set("Blue")


# Lane
lane_frame = tk.Frame(settings_inputs_frame, bg=COLORS["panel"])
lane_frame.pack(side="left", padx=15)

lane_label = tk.Label(
    lane_frame,
    text="Your Lane",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["muted"]
)
lane_label.pack()

lane_combobox = ttk.Combobox(
    lane_frame,
    values=["DSL", "JUG", "MID", "ADL", "SUP"],
    state="readonly",
    width=16,
    style="Draft.TCombobox"
)
lane_combobox.pack()
lane_combobox.set("DSL")

#Draft variables
current_draft = []
drafted_hero_ids = []
draft_history = []
recommendations_displayed = False

ally_picks = []
enemy_picks = []
ally_bans = []
enemy_bans = []

all_heroes = get_all_heroes()
hero_names = [hero[1] for hero in all_heroes]

#Draft workspace

draft_workspace_frame = tk.Frame(
    main_frame,
    bg=COLORS["background"],
    highlightbackground=COLORS["gold"],
    highlightcolor=COLORS["gold"],
    highlightthickness=1
)
draft_workspace_frame.pack(pady=(18, 25), fill="x", ipadx=8, ipady=6)

draft_title = tk.Label(
    draft_workspace_frame,
    text="DRAFT",
    font=("Arial", 22, "bold"),
    bg=COLORS["background"],
    fg=COLORS["gold"]
)
draft_title.pack(pady=(0, 15))


draft_columns_frame = tk.Frame(draft_workspace_frame, bg=COLORS["background"])
draft_columns_frame.pack()


##Blue team column

blue_frame = tk.Frame(
    draft_columns_frame,
    width=440,
    height=380,
    bg=COLORS["panel"],
    highlightbackground=COLORS["blue"],
    highlightthickness=2
)
blue_frame.pack(
    side="left",
    padx=14,
    ipadx=6,
    ipady=10
)
blue_frame.pack_propagate(False)


blue_label = tk.Label(
    blue_frame,
    text="BLUE TEAM",
    font=("Arial", 16, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["blue_light"]
)
blue_label.pack(pady=(0, 10))


blue_ban_label = tk.Label(
    blue_frame,
    text="BANS",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["text"]
)
blue_ban_label.pack()


blue_bans_frame = tk.Frame(blue_frame, bg=COLORS["panel"])
blue_bans_frame.pack(pady=8)


blue_pick_label = tk.Label(
    blue_frame,
    text="PICKS",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["text"]
)
blue_pick_label.pack(pady=(10, 0))


blue_picks_frame = tk.Frame(blue_frame, bg=COLORS["panel"])
blue_picks_frame.pack(pady=8)


## Center draft control

draft_controls_frame = tk.Frame(
    draft_columns_frame,
    width=300,
    height=300,
    bg=COLORS["panel"],
    highlightbackground=COLORS["blue"],
    highlightthickness=2
)
draft_controls_frame.pack(
    side="left",
    padx=12,
    ipadx=10,
    ipady=18
)
draft_controls_frame.pack_propagate(False)


draft_action_label = tk.Label(
    draft_controls_frame,
    text="Blue Ban",
    font=("Arial", 20, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["blue_light"]
)
draft_action_label.pack(pady=10)


input_frame = tk.Frame(draft_controls_frame, bg=COLORS["panel"])
input_frame.pack(pady=5)


hero_combobox = ttk.Combobox(
    input_frame,
    values=hero_names,
    width=24,
    style="Draft.TCombobox"
)
hero_combobox.pack(
    side="left",
    padx=5
)


confirm_button = tk.Button(
    input_frame,
    text="Confirm",
    command=confirm_draft,
    bg=COLORS["blue"],
    fg="white",
    activebackground=COLORS["blue_light"],
    activeforeground=COLORS["background"],
    relief="flat",
    padx=10,
    pady=6,
    font=("Arial", 10, "bold")
)
confirm_button.pack(
    side="left",
    padx=5
)

draft_history_buttons = tk.Frame(draft_controls_frame, bg=COLORS["panel"])
draft_history_buttons.pack(pady=(5, 0))

undo_button = tk.Button(
    draft_history_buttons,
    text="Undo",
    command=undo_last_draft_action,
    bg=COLORS["panel_light"],
    fg=COLORS["text"],
    activebackground=COLORS["blue"],
    activeforeground="white",
    relief="flat",
    padx=12,
    pady=5
)
undo_button.pack(side="left", padx=5)

reset_button = tk.Button(
    draft_history_buttons,
    text="Reset Draft",
    command=reset_draft,
    bg=COLORS["panel_light"],
    fg=COLORS["text"],
    activebackground=COLORS["red"],
    activeforeground="white",
    relief="flat",
    padx=12,
    pady=5
)
reset_button.pack(side="left", padx=5)


analyze_button = tk.Button(
    draft_controls_frame,
    text="ANALYZE",
    font=("Arial", 15, "bold"),
    command=analyze_draft,
    bg=COLORS["gold"],
    fg=COLORS["background"],
    activebackground="#FFE6A8",
    activeforeground=COLORS["background"],
    relief="flat",
    padx=26,
    pady=10
)
analyze_button.pack(pady=(15, 5))


## Red team column

red_frame = tk.Frame(
    draft_columns_frame,
    width=440,
    height=380,
    bg=COLORS["panel"],
    highlightbackground=COLORS["red"],
    highlightthickness=2
)
red_frame.pack(
    side="left",
    padx=14,
    ipadx=6,
    ipady=10
)
red_frame.pack_propagate(False)


red_label = tk.Label(
    red_frame,
    text="RED TEAM",
    font=("Arial", 16, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["red_light"]
)
red_label.pack(pady=(0, 10))


red_ban_label = tk.Label(
    red_frame,
    text="BANS",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["text"]
)
red_ban_label.pack()


red_bans_frame = tk.Frame(red_frame, bg=COLORS["panel"])
red_bans_frame.pack(pady=8)


red_pick_label = tk.Label(
    red_frame,
    text="PICKS",
    font=("Arial", 11, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["text"]
)
red_pick_label.pack(pady=(10, 0))


red_picks_frame = tk.Frame(red_frame, bg=COLORS["panel"])
red_picks_frame.pack(pady=8)


#Recommendation Area
recommendation_frame = tk.Frame(
    main_frame,
    bg=COLORS["panel"],
    highlightbackground=COLORS["gold"],
    highlightthickness=2
)
recommendation_frame.pack(pady=(10, 30), ipadx=10, ipady=4)

recommendation_label = tk.Label(
    recommendation_frame, 
    text="Recommendations", 
    font=("Arial", 20, "bold"),
    bg=COLORS["panel"],
    fg=COLORS["gold"]
)

recommendation_label.pack(pady=10)

recommendation_container = tk.Frame(recommendation_frame, bg=COLORS["panel"])
recommendation_container.pack(pady=10)

recommendation_canvas = tk.Canvas(
    recommendation_container, 
    width=500, 
    height=360,
    bg=COLORS["panel"],
    highlightthickness=0
)

recommendation_scrollbar = tk.Scrollbar(
    recommendation_container, 
    orient="vertical", 
    command=recommendation_canvas.yview,
    bg=COLORS["panel"],
    troughcolor=COLORS["background"],
    activebackground=COLORS["gold"]
)

recommendation_list_frame = tk.Frame(recommendation_canvas, bg=COLORS["panel"])

recommendation_list_frame.bind(
    "<Configure>", 
    lambda event: recommendation_canvas.configure(
        scrollregion=recommendation_canvas.bbox("all")
    )
)

recommendation_window = recommendation_canvas.create_window(
    (0, 0), 
    window=recommendation_list_frame, 
    anchor="nw"
)

recommendation_canvas.bind(
    "<Configure>", 
    lambda event: recommendation_canvas.itemconfig(
        recommendation_window, 
        width=event.width
    )
)

recommendation_canvas.pack(side="left")

recommendation_scrollbar.pack(side="right", fill="y")

update_hero_list()
update_draft_board()

window.mainloop()
