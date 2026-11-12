import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

import admin_data


class DatabaseAdminApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AoV Database Admin")
        self.root.geometry("1180x820")
        self.root.minsize(1000, 700)
        self.hero_ids_by_label = {}
        self.tournament_ids_by_label = {}
        self.selected_tournament_id = None

        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        heading = ttk.Label(
            self.root,
            text="Arena of Valor Database Admin",
            font=("Segoe UI", 18, "bold"),
        )
        heading.pack(anchor="w", padx=16, pady=(14, 4))

        ttk.Label(
            self.root,
            text=f"Official database: {admin_data.DATABASE_PATH}",
        ).pack(anchor="w", padx=16, pady=(0, 12))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.heroes_tab = ttk.Frame(self.notebook, padding=12)
        self.tournaments_tab = ttk.Frame(self.notebook, padding=12)
        self.matches_tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(self.heroes_tab, text="Heroes / Lanes")
        self.notebook.add(self.tournaments_tab, text="Tournaments")
        self.notebook.add(self.matches_tab, text="Add Match")

        self._build_heroes_tab()
        self._build_tournaments_tab()
        self._build_matches_tab()

    def _build_heroes_tab(self):
        hero_table = ttk.Frame(self.heroes_tab)
        hero_table.pack(fill="both", expand=True)
        self.hero_tree = ttk.Treeview(
            hero_table,
            columns=("id", "name", "lane"),
            show="headings",
            height=22,
        )
        for column, title, width in (
            ("id", "Hero ID", 100),
            ("name", "Hero", 360),
            ("lane", "Current Lane", 180),
        ):
            self.hero_tree.heading(column, text=title)
            self.hero_tree.column(column, width=width, anchor="w")
        hero_scrollbar = ttk.Scrollbar(
            hero_table,
            orient="vertical",
            command=self.hero_tree.yview,
        )
        self.hero_tree.configure(yscrollcommand=hero_scrollbar.set)
        self.hero_tree.pack(side="left", fill="both", expand=True)
        hero_scrollbar.pack(side="right", fill="y")
        self.hero_tree.bind("<<TreeviewSelect>>", self._select_hero)

        controls = ttk.Frame(self.heroes_tab)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Label(controls, text="Selected hero lane:").pack(side="left")
        self.lane_var = tk.StringVar()
        self.lane_combo = ttk.Combobox(
            controls,
            textvariable=self.lane_var,
            values=admin_data.LANES,
            state="readonly",
            width=12,
        )
        self.lane_combo.pack(side="left", padx=8)
        ttk.Button(
            controls,
            text="Save lane",
            command=self.save_lane,
        ).pack(side="left")
        ttk.Label(
            controls,
            text="Lane changes apply to analysis of historical matches too.",
        ).pack(side="left", padx=14)

    def _build_tournaments_tab(self):
        tournament_table = ttk.Frame(self.tournaments_tab)
        tournament_table.pack(fill="both", expand=True)
        self.tournament_tree = ttk.Treeview(
            tournament_table,
            columns=("id", "name", "start", "end"),
            show="headings",
            height=13,
        )
        for column, title, width in (
            ("id", "ID", 70),
            ("name", "Tournament", 470),
            ("start", "Start date", 150),
            ("end", "End date", 150),
        ):
            self.tournament_tree.heading(column, text=title)
            self.tournament_tree.column(column, width=width, anchor="w")
        tournament_scrollbar = ttk.Scrollbar(
            tournament_table,
            orient="vertical",
            command=self.tournament_tree.yview,
        )
        self.tournament_tree.configure(yscrollcommand=tournament_scrollbar.set)
        self.tournament_tree.pack(side="left", fill="both", expand=True)
        tournament_scrollbar.pack(side="right", fill="y")
        self.tournament_tree.bind(
            "<<TreeviewSelect>>",
            self._select_tournament,
        )

        form = ttk.LabelFrame(
            self.tournaments_tab,
            text="Tournament details",
            padding=10,
        )
        form.pack(fill="x", pady=(12, 0))
        self.tournament_name_var = tk.StringVar()
        self.tournament_start_var = tk.StringVar()
        self.tournament_end_var = tk.StringVar()
        self._labeled_entry(form, "Name", self.tournament_name_var, 0)
        self._labeled_entry(
            form,
            "Start date (YYYY-MM-DD)",
            self.tournament_start_var,
            1,
        )
        self._labeled_entry(
            form,
            "End date (YYYY-MM-DD)",
            self.tournament_end_var,
            2,
        )

        buttons = ttk.Frame(form)
        buttons.grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Button(
            buttons,
            text="Add tournament",
            command=self.add_tournament,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            buttons,
            text="Save selected",
            command=self.update_tournament,
        ).pack(side="left", padx=6)
        ttk.Button(
            buttons,
            text="Delete selected",
            command=self.delete_tournament,
        ).pack(side="left", padx=6)
        ttk.Button(
            buttons,
            text="Clear form",
            command=self.clear_tournament_form,
        ).pack(side="left", padx=6)

    def _build_matches_tab(self):
        metadata = ttk.LabelFrame(
            self.matches_tab,
            text="Match details",
            padding=10,
        )
        metadata.pack(fill="x")

        self.match_tournament_var = tk.StringVar()
        self.match_date_var = tk.StringVar()
        self.match_winner_var = tk.StringVar()
        ttk.Label(metadata, text="Tournament").grid(
            row=0, column=0, sticky="w", padx=(0, 6), pady=4
        )
        self.match_tournament_combo = ttk.Combobox(
            metadata,
            textvariable=self.match_tournament_var,
            state="readonly",
            width=55,
        )
        self.match_tournament_combo.grid(
            row=0, column=1, sticky="w", padx=(0, 18), pady=4
        )
        ttk.Label(metadata, text="Match date (YYYY-MM-DD)").grid(
            row=0, column=2, sticky="w", padx=(0, 6), pady=4
        )
        ttk.Entry(
            metadata,
            textvariable=self.match_date_var,
            width=16,
        ).grid(row=0, column=3, sticky="w", padx=(0, 18), pady=4)
        ttk.Label(metadata, text="Winner").grid(
            row=0, column=4, sticky="w", padx=(0, 6), pady=4
        )
        self.winner_combo = ttk.Combobox(
            metadata,
            textvariable=self.match_winner_var,
            values=("Blue", "Red"),
            state="readonly",
            width=10,
        )
        self.winner_combo.grid(row=0, column=5, sticky="w", pady=4)

        draft = ttk.LabelFrame(
            self.matches_tab,
            text="Draft order",
            padding=10,
        )
        draft.pack(fill="x", pady=12)
        self.draft_vars = []
        self.draft_combos = []
        for index, (side, action) in enumerate(admin_data.DRAFT_ORDER):
            column = index // 6
            row = index % 6
            slot = index + 1
            ttk.Label(
                draft,
                text=f"{slot:02d}. {side} {action}",
                width=17,
            ).grid(row=row, column=column * 2, sticky="w", padx=(2, 6), pady=5)
            variable = tk.StringVar()
            combo = ttk.Combobox(
                draft,
                textvariable=variable,
                state="readonly",
                width=27,
            )
            combo.grid(
                row=row,
                column=column * 2 + 1,
                sticky="ew",
                padx=(0, 18),
                pady=5,
            )
            self.draft_vars.append(variable)
            self.draft_combos.append(combo)
        for column in range(3):
            draft.columnconfigure(column * 2 + 1, weight=1)

        buttons = ttk.Frame(self.matches_tab)
        buttons.pack(fill="x", pady=(0, 12))
        ttk.Button(
            buttons,
            text="Save match",
            command=self.save_match,
        ).pack(side="left")
        ttk.Button(
            buttons,
            text="Clear draft",
            command=self.clear_match_form,
        ).pack(side="left", padx=8)
        self.backup_status = ttk.Label(buttons, text="")
        self.backup_status.pack(side="left", padx=12)

        recent = ttk.LabelFrame(
            self.matches_tab,
            text="Recently added matches",
            padding=8,
        )
        recent.pack(fill="both", expand=True)
        self.match_tree = ttk.Treeview(
            recent,
            columns=("id", "tournament", "date", "winner"),
            show="headings",
            height=8,
        )
        for column, title, width in (
            ("id", "Match ID", 90),
            ("tournament", "Tournament", 440),
            ("date", "Date", 140),
            ("winner", "Winner", 100),
        ):
            self.match_tree.heading(column, text=title)
            self.match_tree.column(column, width=width, anchor="w")
        self.match_tree.pack(fill="both", expand=True)

    @staticmethod
    def _labeled_entry(parent, label, variable, row):
        ttk.Label(parent, text=label).grid(
            row=row,
            column=0,
            sticky="w",
            padx=(0, 10),
            pady=4,
        )
        ttk.Entry(parent, textvariable=variable, width=58).grid(
            row=row,
            column=1,
            sticky="w",
            pady=4,
        )

    def refresh_all(self):
        try:
            self._refresh_heroes()
            self._refresh_tournaments()
            self._refresh_recent_matches()
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Unable to load database",
                str(error),
                parent=self.root,
            )

    def _refresh_heroes(self):
        self.hero_tree.delete(*self.hero_tree.get_children())
        self.hero_names_by_id = {}
        heroes = admin_data.get_heroes()
        for hero_id, name, lane in heroes:
            self.hero_tree.insert("", "end", values=(hero_id, name, lane))
            self.hero_names_by_id[hero_id] = name

        all_hero_labels = [
            f"{name} [{hero_id}]"
            for hero_id, name, _ in heroes
        ]
        self.hero_ids_by_label = {
            label: hero_id
            for hero_id, name, _ in heroes
            for label in (f"{name} [{hero_id}]",)
        }
        self._refresh_draft_options(all_hero_labels)

    def _refresh_draft_options(self, hero_labels):
        no_ban_label = "No Ban"
        self.hero_ids_by_label[no_ban_label] = None
        for index, (_, action) in enumerate(admin_data.DRAFT_ORDER):
            values = [
                label
                for label in hero_labels
                if self.hero_ids_by_label[label] is not None
            ]
            if action == "Ban":
                values.insert(0, no_ban_label)
            self.draft_combos[index]["values"] = values

    def _refresh_tournaments(self):
        self.tournament_tree.delete(*self.tournament_tree.get_children())
        tournaments = admin_data.get_tournaments()
        self.tournament_ids_by_label = {}
        for tournament_id, name, start_date, end_date in tournaments:
            self.tournament_tree.insert(
                "",
                "end",
                iid=str(tournament_id),
                values=(
                    tournament_id,
                    name,
                    start_date or "",
                    end_date or "",
                ),
            )
            label = f"{tournament_id} | {name}"
            self.tournament_ids_by_label[label] = tournament_id
        self.match_tournament_combo["values"] = tuple(
            self.tournament_ids_by_label
        )
        if (
            self.match_tournament_var.get()
            not in self.tournament_ids_by_label
        ):
            self.match_tournament_var.set(
                next(iter(self.tournament_ids_by_label), "")
            )

    def _refresh_recent_matches(self):
        self.match_tree.delete(*self.match_tree.get_children())
        for match_id, tournament, match_date, winner in admin_data.get_recent_matches():
            self.match_tree.insert(
                "",
                "end",
                values=(match_id, tournament or "(unknown)", match_date, winner),
            )

    def _select_hero(self, _event):
        selection = self.hero_tree.selection()
        if not selection:
            return
        _, _, lane = self.hero_tree.item(selection[0], "values")
        self.lane_var.set(lane)

    def _select_tournament(self, _event):
        selection = self.tournament_tree.selection()
        if not selection:
            return
        tournament_id, name, start_date, end_date = self.tournament_tree.item(
            selection[0],
            "values",
        )
        self.selected_tournament_id = int(tournament_id)
        self.tournament_name_var.set(name)
        self.tournament_start_var.set(start_date)
        self.tournament_end_var.set(end_date)

    def _show_write_result(self, result, subject):
        _, backup_path = result
        self.backup_status.config(text=f"Backup saved: {backup_path.name}")
        messagebox.showinfo(
            "Saved",
            f"{subject} saved successfully.\n\nBackup: {backup_path}",
            parent=self.root,
        )

    def save_lane(self):
        selection = self.hero_tree.selection()
        if not selection:
            messagebox.showwarning(
                "Select a hero",
                "Select a hero before changing its lane.",
                parent=self.root,
            )
            return
        hero_id = int(self.hero_tree.item(selection[0], "values")[0])
        try:
            result = admin_data.update_hero_lane(hero_id, self.lane_var.get())
            self._show_write_result(result, "Hero lane")
            self.refresh_all()
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror("Could not save lane", str(error), parent=self.root)

    def _save_tournament(self, tournament_id):
        result = admin_data.save_tournament(
            self.tournament_name_var.get(),
            self.tournament_start_var.get().strip(),
            self.tournament_end_var.get().strip(),
            tournament_id,
        )
        self._show_write_result(result, "Tournament")
        self.refresh_all()

    def add_tournament(self):
        try:
            result = admin_data.save_tournament(
                self.tournament_name_var.get(),
                self.tournament_start_var.get().strip(),
                self.tournament_end_var.get().strip(),
            )
            self._show_write_result(result, "Tournament")
            self.clear_tournament_form()
            self.refresh_all()
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not add tournament",
                str(error),
                parent=self.root,
            )

    def update_tournament(self):
        if self.selected_tournament_id is None:
            messagebox.showwarning(
                "Select a tournament",
                "Select a tournament before saving changes.",
                parent=self.root,
            )
            return
        try:
            self._save_tournament(self.selected_tournament_id)
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not update tournament",
                str(error),
                parent=self.root,
            )

    def delete_tournament(self):
        if self.selected_tournament_id is None:
            messagebox.showwarning(
                "Select a tournament",
                "Select a tournament before deleting it.",
                parent=self.root,
            )
            return
        if not messagebox.askyesno(
            "Delete tournament",
            "Delete the selected tournament? Tournaments with matches cannot be deleted.",
            parent=self.root,
        ):
            return
        try:
            result = admin_data.delete_tournament(self.selected_tournament_id)
            self._show_write_result(result, "Tournament")
            self.clear_tournament_form()
            self.refresh_all()
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not delete tournament",
                str(error),
                parent=self.root,
            )

    def clear_tournament_form(self):
        self.selected_tournament_id = None
        self.tournament_tree.selection_remove(
            self.tournament_tree.selection()
        )
        self.tournament_name_var.set("")
        self.tournament_start_var.set("")
        self.tournament_end_var.set("")

    def save_match(self):
        tournament_id = self.tournament_ids_by_label.get(
            self.match_tournament_var.get()
        )
        if tournament_id is None:
            messagebox.showwarning(
                "Select a tournament",
                "Select an existing tournament before saving a match.",
                parent=self.root,
            )
            return

        hero_ids = []
        for index, variable in enumerate(self.draft_vars):
            hero_label = variable.get()
            hero_id = self.hero_ids_by_label.get(hero_label)
            if hero_id is None:
                side, action = admin_data.DRAFT_ORDER[index]
                messagebox.showwarning(
                    "Incomplete draft",
                    f"Choose a hero for slot {index + 1} ({side} {action}).",
                    parent=self.root,
                )
                return
            hero_ids.append(hero_id)

        try:
            result = admin_data.save_match(
                tournament_id,
                self.match_date_var.get().strip(),
                self.match_winner_var.get(),
                hero_ids,
            )
            match_id, backup_path = result
            self.backup_status.config(text=f"Backup saved: {backup_path.name}")
            self.clear_match_form()
            self.refresh_all()
            messagebox.showinfo(
                "Match saved",
                f"Match {match_id} was saved successfully.\n\n"
                f"Backup: {backup_path}",
                parent=self.root,
            )
        except (OSError, sqlite3.Error, ValueError) as error:
            messagebox.showerror(
                "Could not save match",
                str(error),
                parent=self.root,
            )

    def clear_match_form(self):
        for variable in self.draft_vars:
            variable.set("")
        self.match_date_var.set("")
        self.match_winner_var.set("")


def main():
    root = tk.Tk()
    try:
        admin_data.validate_database()
    except (OSError, sqlite3.Error, ValueError) as error:
        messagebox.showerror(
            "Database unavailable",
            str(error),
            parent=root,
        )
        root.destroy()
        return

    DatabaseAdminApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
