import tkinter as tk
from tkinter import ttk
import sqlite3

from recommendation import (get_draft_position, recommend_heroes_with_prediction)
from matches_input import get_hero_id

connection = sqlite3.connect("aov.db")
cursor = connection.cursor()

def get_all_heroes():
    connection = sqlite3.connect("aov.db")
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
    
    update_draft_board()
    update_hero_list()
    
    next_side, next_action = get_draft_position(mode, current_draft)
    
    draft_action_label.config(
        text=f"{next_side} {next_action}"
    )

def enter_confirm(event):
    confirm_draft()

def analyze_draft():
    mode = mode_combobox.get()
    my_side = side_combobox.get()
    my_lane = lane_combobox.get()
    
    recommendations = recommend_heroes_with_prediction(mode, current_draft, ally_picks, enemy_picks, drafted_hero_ids, my_lane, cursor)
    
    for widget in recommendation_list_frame.winfo_children():
        widget.destroy()
        
    header_frame = tk.Frame(recommendation_list_frame)
    
    header_frame.pack(
        fill="x", 
        pady=(0,5)
    )
    
    tk.Label(
        header_frame, 
        text="#", 
        font=("Arial", 11, "bold"), 
        width=4
    ).pack(side="left")
    
    tk.Label(
        header_frame, 
        text="Hero", 
        font=("Arial", 11, "bold"), 
        width=20, 
        anchor="w"
    ).pack(side="left")
    
    tk.Label(
        header_frame, 
        text="Score", 
        font=("Arial", 11, "bold"), 
        width=10, 
        anchor="e"
    ).pack(side="left")
    
    for index, (hero_id, hero_name, score) in enumerate(recommendations, start=1):
        recommendation_row = tk.Frame(recommendation_list_frame)
        
        recommendation_row.pack(fill="x", pady=2)
        
        rank_label = tk.Label(
            recommendation_row, 
            text=f"{index}.", 
            font=("Arial", 14), 
            width=4
        )
        
        rank_label.pack(side="left")
        
        hero_label = tk.Label(
            recommendation_row, 
            text=hero_name, 
            font=("Arial", 14), 
            width=20, 
            anchor="w"
        )
        
        hero_label.pack(side="left")
        
        score_label = tk.Label(
            recommendation_row, 
            text=f"{score}", 
            font=("Arial", 14), 
            width=10, 
            anchor="e"
        )
        
        score_label.pack(side="left")
        
def create_draft_slot(parent_frame, hero_name=None):
    if hero_name is None:
        display_name = ""
    else:
        display_name = hero_name
        
    slot = tk.Label(
        parent_frame, 
        text=display_name, 
        width=12, 
        height=2, 
        relief="solid", 
        borderwidth=1
    )
    
    slot.pack(
        side="left", 
        padx=2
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
        create_draft_slot(
            blue_bans_frame,
            "No Ban" if hero_name is None else hero_name
        )

    for _ in range(5 - len(blue_bans)):
        create_draft_slot(blue_bans_frame)

    for hero_name in blue_picks:
        create_draft_slot(blue_picks_frame, hero_name)

    for _ in range(5 - len(blue_picks)):
        create_draft_slot(blue_picks_frame)

    for hero_name in red_bans:
        create_draft_slot(
            red_bans_frame,
            "No Ban" if hero_name is None else hero_name
        )

    for _ in range(5 - len(red_bans)):
        create_draft_slot(red_bans_frame)

    for hero_name in red_picks:
        create_draft_slot(red_picks_frame, hero_name)

    for _ in range(5 - len(red_picks)):
        create_draft_slot(red_picks_frame)
        
#Create window + Scroller
window = tk.Tk()

window.bind("<Return>", enter_confirm)

canvas = tk.Canvas(window)

scrollbar = tk.Scrollbar(
    window, 
    orient="vertical", 
    command=canvas.yview
)

main_frame = tk.Frame(canvas)

main_frame.bind(
    "<Configure>", 
    lambda event: canvas.configure(
        scrollregion=canvas.bbox("all")
    )
)

canvas.create_window(
    (0, 0), 
    window=main_frame, 
    anchor="nw"
)

canvas.configure(yscrollcommand=scrollbar.set)

canvas.pack(
    side="left", 
    fill="both", 
    expand=True
)

scrollbar.pack(
    side="right", 
    fill="y"
)

window.title("Arena of Valor Draft Assistant")
window.geometry("1200x700")

#Add title
title_label = tk.Label(
    main_frame, 
    text="Arena of Valor Draft Assistant", 
    font=("Arial", 24)
)

title_label.pack(pady=(20, 15))

mode_label = tk.Label(
    main_frame, 
    text="Mode:"
)

#Add mode selector
mode_label.pack()

mode_combobox = ttk.Combobox(
    main_frame, 
    values=["Ranking", "Tournament"], 
    state="readonly"
)

mode_combobox.pack(pady=5)

mode_combobox.set("Ranking")

#Add user's side
side_label = tk.Label(
    main_frame, 
    text="Your Side:"
)

side_label.pack()

side_combobox = ttk.Combobox(
    main_frame, 
    values = ["Blue", "Red"], 
    state="readonly"
)

side_combobox.pack(pady=5)

side_combobox.set("Blue")

#Add user's lane
lane_label = tk.Label(
    main_frame, 
    text="Your Lane:"
)

lane_label.pack()

lane_combobox = ttk.Combobox(
    main_frame, 
    values = ["DSL", "JUG", "MID", "ADL", "SUP"], 
    state="readonly"
)

lane_combobox.pack(pady=5)

lane_combobox.set("DSL")

#Draft variables
current_draft = []
drafted_hero_ids = []

ally_picks = []
enemy_picks = []
ally_bans = []
enemy_bans = []

all_heroes = get_all_heroes()
hero_names = [hero[1] for hero in all_heroes]

#Draft Area
draft_controls_frame = tk.Frame(main_frame)

draft_controls_frame.pack(pady=20)

draft_action_label = tk.Label(
    draft_controls_frame, 
    text="Blue Ban", 
    font=("Arial", 18)
)

draft_action_label.pack(pady=10)

input_frame = tk.Frame(draft_controls_frame)

input_frame.pack(pady=5)

hero_combobox = ttk.Combobox(
    input_frame, 
    values=hero_names, 
    width=30
)

hero_combobox.pack(side="left", padx=5)

update_hero_list()

confirm_button = tk.Button(
    input_frame, 
    text="Confirm", 
    command=confirm_draft
)

confirm_button.pack(side="left", padx=5)

analyze_button = tk.Button(
    draft_controls_frame, 
    text="ANALYZE", 
    font=("Arial", 14), 
    command=analyze_draft
)

analyze_button.pack(pady=15)

#History Area -> Draft Board
draft_board_frame = tk.Frame(main_frame)

draft_board_frame.pack(pady=(10,15))

draft_board_title = tk.Label(
    draft_board_frame, 
    text="Draft Board", 
    font=("Arial", 18)
)

draft_board_title.pack(pady=(0,10))

teams_frame = tk.Frame(draft_board_frame)

teams_frame.pack()

blue_frame = tk.Frame(teams_frame, width=450)
blue_frame.pack(side="left", padx=20)

red_frame = tk.Frame(teams_frame, width=450)
red_frame.pack(side="left", padx=20)

blue_label = tk.Label(
    blue_frame, 
    text="BLUE TEAM", 
    font=("Arial", 15)
)

blue_label.pack(pady=(0,10))

blue_ban_label = tk.Label(
    blue_frame, 
    text="BANS", 
    font=("Arial", 12)
)

blue_ban_label.pack()

blue_bans_frame = tk.Frame(blue_frame)
blue_bans_frame.pack(pady=5)

blue_pick_label = tk.Label(
    blue_frame, 
    text="PICKS", 
    font=("Arial", 12)
)

blue_pick_label.pack(pady=(10,0))

blue_picks_frame = tk.Frame(blue_frame)
blue_picks_frame.pack(pady=5)

red_label = tk.Label(
    red_frame, 
    text="RED TEAM", 
    font=("Arial", 15)
)

red_label.pack(pady=(0,10))

red_ban_label = tk.Label(
    red_frame, 
    text="BANS", 
    font=("Arial", 12)
)

red_ban_label.pack()

red_bans_frame = tk.Frame(red_frame)
red_bans_frame.pack(pady=5)

red_pick_label = tk.Label(
    red_frame, 
    text="PICKS", 
    font=("Arial", 12)
)

red_pick_label.pack(pady=(10,0))

red_picks_frame = tk.Frame(red_frame)
red_picks_frame.pack(pady=5)


#Recommendation Area
recommendation_frame = tk.Frame(main_frame)
recommendation_frame.pack(pady=(10,30))

recommendation_label = tk.Label(
    recommendation_frame, 
    text="Recommendations", 
    font=("Arial", 18)
)

recommendation_label.pack(pady=10)

recommendation_list_frame = tk.Frame(recommendation_frame)
recommendation_list_frame.pack(pady=10)

window.mainloop()