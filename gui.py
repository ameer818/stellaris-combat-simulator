import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

from models.weapon import Weapon
from models.ship import Ship
from models.weapon_setup import WeaponSetup
from simulation.parallel import run_simulation_with_setup


class WeaponListFrame(ttk.Frame):
    """
    A frame that allows management of a list of weapons in a setup.
    """
    def __init__(self, parent, title, weapons_list=None):
        super().__init__(parent, padding=10)
        self.parent = parent  # Store reference to parent
        self.title_label = ttk.Label(self, text=title, font=("TkDefaultFont", 11, "bold"))
        self.title_label.grid(row=0, column=0, columnspan=5, sticky="w", padx=5, pady=5)
        
        # Create a frame for the weapon list
        self.list_frame = ttk.Frame(self)
        self.list_frame.grid(row=1, column=0, columnspan=5, sticky="nsew", padx=5, pady=5)
        
        # Initialize weapons list if provided
        self.weapons_list = weapons_list if weapons_list else []
        self.weapon_vars = []
        
        # Create listbox to display the weapons
        self.weapons_listbox = tk.Listbox(self.list_frame, width=40, height=6)
        self.weapons_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.list_frame, orient="vertical", command=self.weapons_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.weapons_listbox.config(yscrollcommand=scrollbar.set)
        
        # Display initial weapons
        self.refresh_weapon_list()
        
        # Control buttons
        self.add_btn = ttk.Button(self, text="Add Weapon", command=self.add_weapon)
        self.add_btn.grid(row=2, column=0, padx=5, pady=5)
        
        self.clone_btn = ttk.Button(self, text="Clone Weapon", command=self.clone_weapon)
        self.clone_btn.grid(row=2, column=1, padx=5, pady=5)
        
        self.edit_btn = ttk.Button(self, text="Edit Settings", command=self.edit_weapon)
        self.edit_btn.grid(row=2, column=2, padx=5, pady=5)
        
        self.remove_btn = ttk.Button(self, text="Remove Weapon", command=self.remove_weapon)
        self.remove_btn.grid(row=2, column=3, padx=5, pady=5)
        
        self.clear_btn = ttk.Button(self, text="Clear All", command=self.clear_weapons)
        self.clear_btn.grid(row=2, column=4, padx=5, pady=5)
    
    def refresh_weapon_list(self):
        """
        Updates the listbox with the current list of weapons
        """
        self.weapons_listbox.delete(0, tk.END)
        for weapon in self.weapons_list:
            self.weapons_listbox.insert(tk.END, weapon.key)
    
    def add_weapon(self):
        """
        Opens dialog to add a weapon to the setup
        """
        # Find the main application window by traversing up the widget hierarchy
        main_app = self.winfo_toplevel()
        
        weapon_selection = WeaponSelectionDialog(self, main_app)
        if weapon_selection.result:
            weapon, tracking_offset, weapon_mod, hit_bonus = weapon_selection.result
            self.weapons_list.append(weapon)
            self.weapon_vars.append({
                "tracking_offset": tracking_offset,
                "weapon_mod": weapon_mod,
                "hit_bonus": hit_bonus
            })
            self.refresh_weapon_list()
            
            # Select the newly added weapon
            last_index = len(self.weapons_list) - 1
            self.weapons_listbox.selection_clear(0, tk.END)
            self.weapons_listbox.selection_set(last_index)
            self.weapons_listbox.see(last_index)
    
    def clone_weapon(self):
        """
        Clones the selected weapon with all its settings
        """
        selected_idx = self.weapons_listbox.curselection()
        if not selected_idx:
            messagebox.showinfo("No Selection", "Please select a weapon to clone.")
            return
        
        idx = selected_idx[0]
        weapon = self.weapons_list[idx]
        settings = self.weapon_vars[idx]
        
        # Clone the weapon and its settings
        self.weapons_list.append(weapon)
        self.weapon_vars.append({
            "tracking_offset": settings["tracking_offset"],
            "weapon_mod": settings["weapon_mod"],
            "hit_bonus": settings["hit_bonus"]
        })
        
        self.refresh_weapon_list()
        
        # Select the newly cloned weapon
        last_index = len(self.weapons_list) - 1
        self.weapons_listbox.selection_clear(0, tk.END)
        self.weapons_listbox.selection_set(last_index)
        self.weapons_listbox.see(last_index)
        
        messagebox.showinfo("Weapon Cloned", f"Weapon '{weapon.key}' has been cloned with all settings.")
    
    def edit_weapon(self):
        """
        Edit settings for a selected weapon
        """
        selected_idx = self.weapons_listbox.curselection()
        if not selected_idx:
            messagebox.showinfo("No Selection", "Please select a weapon to edit.")
            return
        
        idx = selected_idx[0]
        weapon = self.weapons_list[idx]
        settings = self.weapon_vars[idx]
        
        weapon_settings = WeaponSettingsDialog(
            self, 
            weapon, 
            settings["tracking_offset"], 
            settings["weapon_mod"], 
            settings["hit_bonus"]
        )
        
        if weapon_settings.result:
            tracking_offset, weapon_mod, hit_bonus = weapon_settings.result
            self.weapon_vars[idx] = {
                "tracking_offset": tracking_offset,
                "weapon_mod": weapon_mod,
                "hit_bonus": hit_bonus
            }
    
    def remove_weapon(self):
        """
        Remove the selected weapon from the list
        """
        selected_idx = self.weapons_listbox.curselection()
        if not selected_idx:
            messagebox.showinfo("No Selection", "Please select a weapon to remove.")
            return
        
        idx = selected_idx[0]
        weapon_key = self.weapons_list[idx].key
        self.weapons_list.pop(idx)
        self.weapon_vars.pop(idx)
        self.refresh_weapon_list()
        
        # Select the next weapon if available
        if self.weapons_list:
            next_idx = min(idx, len(self.weapons_list) - 1)
            self.weapons_listbox.selection_set(next_idx)
            self.weapons_listbox.see(next_idx)
    
    def clear_weapons(self):
        """
        Clear all weapons from the list
        """
        if messagebox.askyesno("Confirm Clear", "Remove all weapons from this setup?"):
            self.weapons_list.clear()
            self.weapon_vars.clear()
            self.refresh_weapon_list()
    
    def get_weapon_setup(self) -> WeaponSetup:
        """
        Creates and returns a WeaponSetup object from the list
        """
        setup = WeaponSetup(self.title_label.cget("text"))
        for idx, weapon in enumerate(self.weapons_list):
            setup.add_weapon(
                weapon,
                self.weapon_vars[idx]["tracking_offset"],
                self.weapon_vars[idx]["weapon_mod"],
                self.weapon_vars[idx]["hit_bonus"]
            )
        return setup


class SearchableCombobox(ttk.Combobox):
    """
    A combobox that filters its dropdown list based on the text entered
    """
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.original_values = []
        self.bind("<KeyRelease>", self.filter_values)
    
    def set_values(self, values):
        """Set the original values and initialize the dropdown"""
        self.original_values = values
        self["values"] = values
    
    def filter_values(self, event):
        """Filter the dropdown values based on the current text"""
        current_text = self.get().lower()
        if not current_text:
            self["values"] = self.original_values
            return
        
        # Filter values that start with the entered text
        filtered_values = [v for v in self.original_values if v.lower().startswith(current_text)]
        
        # If no exact matches, include values that contain the entered text
        if not filtered_values:
            filtered_values = [v for v in self.original_values if current_text in v.lower()]
        
        self["values"] = filtered_values
        
        # Open the dropdown if we have filtered values
        if filtered_values and not self.winfo_ismapped():
            self.event_generate("<Down>")


class WeaponSelectionDialog(tk.Toplevel):
    """
    Dialog for selecting a weapon and configuring its settings
    """
    def __init__(self, parent, main_app):
        super().__init__(parent)
        self.parent = parent
        self.main_app = main_app  # Reference to the main app
        self.title("Add Weapon")
        self.result = None
        
        # Check if weapon keys are loaded
        if not hasattr(self.main_app, 'weapon_keys') or not self.main_app.weapon_keys:
            messagebox.showwarning("No Weapons", "Please load weapon keys first using the 'Load Weapon Keys' button.")
            self.destroy()
            return
        
        # Get the weapons list from the main application
        self.available_weapons = self.main_app.weapon_keys
        
        # Weapon Selection
        ttk.Label(self, text="Select Weapon:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.weapon_var = tk.StringVar()
        
        # Use the searchable combobox instead of standard combobox
        self.weapon_combo = SearchableCombobox(self, textvariable=self.weapon_var, width=30)
        self.weapon_combo.set_values(self.available_weapons)
        self.weapon_combo.grid(row=0, column=1, padx=5, pady=5)
        
        # Add a label explaining the search functionality
        ttk.Label(self, text="(Type to search)", font=("TkDefaultFont", 8)).grid(row=0, column=2, sticky="w", padx=2)
        
        # Settings
        ttk.Label(self, text="Tracking Offset:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.tracking_var = tk.DoubleVar(value=0.0)
        ttk.Entry(self, textvariable=self.tracking_var, width=10).grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(self, text="Damage Multiplier:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.mod_var = tk.DoubleVar(value=1.0)
        ttk.Entry(self, textvariable=self.mod_var, width=10).grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(self, text="Hit Chance Bonus:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
        self.hit_var = tk.DoubleVar(value=0.0)
        ttk.Entry(self, textvariable=self.hit_var, width=10).grid(row=3, column=1, sticky="w", padx=5, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        ttk.Button(button_frame, text="OK", command=self.on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=5)
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        self.wait_window(self)
    
    def on_ok(self):
        weapon_key = self.weapon_var.get()
        if not weapon_key:
            messagebox.showwarning("Selection Required", "Please select a weapon.")
            return
        
        # Find the weapon from the key
        weapon = None
        try:
            # Get weapons list from the main application
            weapons = self.main_app.weapons_list
            weapon = Weapon.find_weapon_by_key(weapons, weapon_key)
            
            if not weapon:
                messagebox.showerror("Weapon Error", f"Weapon '{weapon_key}' not found.")
                return
            
            tracking_offset = self.tracking_var.get()
            weapon_mod = self.mod_var.get()
            hit_bonus = self.hit_var.get()
            
            self.result = (weapon, tracking_offset, weapon_mod, hit_bonus)
            self.destroy()
        except ValueError:
            messagebox.showerror("Input Error", "Please ensure all fields contain valid numbers.")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
            self.destroy()


class WeaponSettingsDialog(tk.Toplevel):
    """
    Dialog for editing weapon settings
    """
    def __init__(self, parent, weapon, tracking_offset, weapon_mod, hit_bonus):
        super().__init__(parent)
        self.parent = parent
        self.title(f"Edit Settings - {weapon.key}")
        self.result = None
        
        # Settings
        ttk.Label(self, text="Tracking Offset:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.tracking_var = tk.DoubleVar(value=tracking_offset)
        ttk.Entry(self, textvariable=self.tracking_var, width=10).grid(row=0, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(self, text="Damage Multiplier:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.mod_var = tk.DoubleVar(value=weapon_mod)
        ttk.Entry(self, textvariable=self.mod_var, width=10).grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        ttk.Label(self, text="Hit Chance Bonus:").grid(row=2, column=0, sticky="w", padx=5, pady=5)
        self.hit_var = tk.DoubleVar(value=hit_bonus)
        ttk.Entry(self, textvariable=self.hit_var, width=10).grid(row=2, column=1, sticky="w", padx=5, pady=5)
        
        # Buttons
        button_frame = ttk.Frame(self)
        button_frame.grid(row=3, column=0, columnspan=2, pady=10)
        
        ttk.Button(button_frame, text="OK", command=self.on_ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.destroy).pack(side=tk.LEFT, padx=5)
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        self.wait_window(self)
    
    def on_ok(self):
        try:
            tracking_offset = self.tracking_var.get()
            weapon_mod = self.mod_var.get()
            hit_bonus = self.hit_var.get()
            
            self.result = (tracking_offset, weapon_mod, hit_bonus)
            self.destroy()
        except ValueError:
            messagebox.showerror("Input Error", "Please ensure all fields contain valid numbers.")


class SimulationGUI(tk.Tk):
    """
    A Tkinter GUI for running the battle simulation.
    """
    def __init__(self):
        super().__init__()
        self.title("Stellaris Weapon Simulator")
        self.geometry("900x800")
        self.resizable(True, True)
        self.weapon_keys = []
        self.weapons_list = []
        self.create_widgets()

    def create_widgets(self):
        # -------------------------------------------------------------------
        # Simulation Parameters Frame
        # -------------------------------------------------------------------
        sim_frame = ttk.LabelFrame(self, text="Simulation Parameters", padding=10)
        sim_frame.pack(fill="x", padx=10, pady=5)

        # CSV file input
        self.csv_path_var = tk.StringVar(value="weapon_components.csv")
        ttk.Label(sim_frame, text="CSV File:").grid(row=0, column=0, sticky="e", padx=2, pady=2)
        ttk.Entry(sim_frame, textvariable=self.csv_path_var, width=50).grid(row=0, column=1, sticky="w", padx=2, pady=2)
        ttk.Button(sim_frame, text="Browse...", command=self.browse_csv).grid(row=0, column=2, padx=2, pady=2)

        # Load weapon keys
        ttk.Button(sim_frame, text="Load Weapon Keys", command=self.load_weapon_keys).grid(row=0, column=3, padx=2, pady=2)

        # Show all keys button
        ttk.Button(sim_frame, text="Show All Keys", command=self.show_all_keys).grid(row=1, column=3, rowspan=2, padx=2, pady=2)

        # Simulations
        self.simulations_var = tk.IntVar(value=10000)
        ttk.Label(sim_frame, text="Simulations:").grid(row=3, column=0, sticky="e", padx=2, pady=2)
        ttk.Entry(sim_frame, textvariable=self.simulations_var, width=10).grid(row=3, column=1, sticky="w", padx=2, pady=2)
        
        # Tick interval
        self.tick_interval_var = tk.DoubleVar(value=0.1)
        ttk.Label(sim_frame, text="Tick Interval:").grid(row=3, column=2, sticky="e", padx=2, pady=2)
        ttk.Entry(sim_frame, textvariable=self.tick_interval_var, width=10).grid(row=3, column=3, sticky="w", padx=2, pady=2)

        # -------------------------------------------------------------------
        # Weapon Setup Frames
        # -------------------------------------------------------------------
        # Create a notebook with tabs for each weapon setup
        self.setup_notebook = ttk.Notebook(self)
        self.setup_notebook.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Setup 1 Tab
        self.setup1_frame = ttk.Frame(self.setup_notebook, padding=5)
        self.setup_notebook.add(self.setup1_frame, text="Setup 1")
        
        # Setup 1 Weapons List
        self.setup1_weapons = WeaponListFrame(self.setup1_frame, "Setup 1 Weapons")
        self.setup1_weapons.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Setup 2 Tab
        self.setup2_frame = ttk.Frame(self.setup_notebook, padding=5)
        self.setup_notebook.add(self.setup2_frame, text="Setup 2")
        
        # Setup 2 Weapons List
        self.setup2_weapons = WeaponListFrame(self.setup2_frame, "Setup 2 Weapons")
        self.setup2_weapons.pack(fill="both", expand=True, padx=5, pady=5)

        # -------------------------------------------------------------------
        # Enemy Ship Parameters Frame
        # -------------------------------------------------------------------
        ship_frame = ttk.LabelFrame(self, text="Enemy Ship Parameters", padding=10)
        ship_frame.pack(fill="x", padx=10, pady=5)

        # Armor
        self.enemy_armor_var = tk.DoubleVar(value=4000)
        ttk.Label(ship_frame, text="Armor:").grid(row=0, column=0, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_armor_var, width=10).grid(row=0, column=1, sticky="w", padx=2, pady=2)

        # Shields
        self.enemy_shields_var = tk.DoubleVar(value=4000)
        ttk.Label(ship_frame, text="Shields:").grid(row=0, column=2, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_shields_var, width=10).grid(row=0, column=3, sticky="w", padx=2, pady=2)

        # Hull
        self.enemy_hull_var = tk.DoubleVar(value=2000)
        ttk.Label(ship_frame, text="Hull:").grid(row=1, column=0, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_hull_var, width=10).grid(row=1, column=1, sticky="w", padx=2, pady=2)

        # Evasion
        self.enemy_evasion_var = tk.DoubleVar(value=0.1)
        ttk.Label(ship_frame, text="Evasion:").grid(row=1, column=2, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_evasion_var, width=10).grid(row=1, column=3, sticky="w", padx=2, pady=2)

        # Shield Hard
        self.enemy_shield_hard_var = tk.DoubleVar(value=0.0)
        ttk.Label(ship_frame, text="Shield Hard:").grid(row=2, column=0, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_shield_hard_var, width=10).grid(row=2, column=1, sticky="w", padx=2, pady=2)

        # Armor Hard
        self.enemy_armor_hard_var = tk.DoubleVar(value=0.0)
        ttk.Label(ship_frame, text="Armor Hard:").grid(row=2, column=2, sticky="e", padx=2, pady=2)
        ttk.Entry(ship_frame, textvariable=self.enemy_armor_hard_var, width=10).grid(row=2, column=3, sticky="w", padx=2, pady=2)

        # -------------------------------------------------------------------
        # Run Simulation Button
        # -------------------------------------------------------------------
        self.run_button = ttk.Button(self, text="Run Simulation", command=self.run_simulation)
        self.run_button.pack(pady=10)

        # -------------------------------------------------------------------
        # Output Display
        # -------------------------------------------------------------------
        output_frame = ttk.LabelFrame(self, text="Simulation Results", padding=10)
        output_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.output_text = scrolledtext.ScrolledText(output_frame, wrap="word")
        self.output_text.pack(fill="both", expand=True)

    # -----------------------------------------------------------------------
    # Event Handlers / Methods
    # -----------------------------------------------------------------------

    def browse_csv(self):
        filename = filedialog.askopenfilename(
            title="Select CSV File",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        if filename:
            self.csv_path_var.set(filename)

    def load_weapon_keys(self):
        """
        Loads weapon keys from the CSV file into the comboboxes.
        """
        csv_path = self.csv_path_var.get()
        try:
            weapons = Weapon.from_csv(csv_path)
            self.weapons_list = weapons
            self.weapon_keys = sorted([w.key for w in weapons])
            if not self.weapon_keys:
                messagebox.showwarning("No Keys", "No weapon keys found in CSV.")
                return
            
            messagebox.showinfo("Keys Loaded", f"Loaded {len(self.weapon_keys)} weapon keys from CSV.")
        except Exception as e:
            messagebox.showerror("CSV Error", f"Error loading CSV file: {e}")

    def show_all_keys(self):
        """
        Displays a new window listing all loaded weapon keys for easy copying.
        """
        if not self.weapon_keys:
            messagebox.showwarning("No Keys", "No weapon keys loaded. Please load keys first.")
            return

        top = tk.Toplevel(self)
        top.title("Available Weapon Keys")
        top.geometry("300x400")
        st = scrolledtext.ScrolledText(top, wrap="word")
        st.pack(fill="both", expand=True, padx=10, pady=10)
        st.insert("1.0", "\n".join(self.weapon_keys))
        st.config(state="disabled")

    def run_simulation(self):
        """
        Gathers parameters and starts the simulation in a background thread.
        """
        # Check if weapon setups have weapons
        setup1 = self.setup1_weapons.get_weapon_setup()
        setup2 = self.setup2_weapons.get_weapon_setup()
        
        if setup1.get_weapon_count() == 0 or setup2.get_weapon_count() == 0:
            messagebox.showwarning("Empty Setup", "Both setups must have at least one weapon.")
            return
        
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", "Running simulation, please wait...")
        self.run_button.config(state="disabled")

        # Gather parameters
        try:
            simulations = int(self.simulations_var.get())
            tick_interval = float(self.tick_interval_var.get())
            enemy_armor = float(self.enemy_armor_var.get())
            enemy_shields = float(self.enemy_shields_var.get())
            enemy_hull = float(self.enemy_hull_var.get())
            enemy_evasion = float(self.enemy_evasion_var.get())
            enemy_shield_hard = float(self.enemy_shield_hard_var.get())
            enemy_armor_hard = float(self.enemy_armor_hard_var.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please ensure all numeric fields are valid.")
            self.run_button.config(state="normal")
            return

        # Start a background thread to avoid freezing the GUI
        thread = threading.Thread(
            target=self.do_run_simulation,
            args=(
                setup1, setup2, simulations, tick_interval,
                enemy_armor, enemy_shields, enemy_hull, enemy_evasion,
                enemy_shield_hard, enemy_armor_hard
            )
        )
        thread.start()

    def do_run_simulation(
        self,
        setup1: WeaponSetup,
        setup2: WeaponSetup,
        simulations: int,
        tick_interval: float,
        enemy_armor: float,
        enemy_shields: float,
        enemy_hull: float,
        enemy_evasion: float,
        enemy_shield_hard: float,
        enemy_armor_hard: float
    ):
        """
        Actually runs the simulation in a background thread, then updates the GUI.
        """
        # Build the enemy ship template
        ship_template = Ship(
            armor=enemy_armor,
            shields=enemy_shields,
            hull=enemy_hull,
            evasion=enemy_evasion,
            shield_hard=enemy_shield_hard,
            armor_hard=enemy_armor_hard
        )
        
        # Override the tick interval in the core simulation
        from simulation.core import simulate_battle_with_weapon_setup_tick_based
        original_func = simulate_battle_with_weapon_setup_tick_based
        
        def modified_func(weapon_setup, ship):
            return original_func(weapon_setup, ship, tick_interval)
        
        # Temporarily monkey patch the function
        import simulation.core
        simulation.core.simulate_battle_with_weapon_setup_tick_based = modified_func

        # Run simulation for each weapon setup
        try:
            avg_time1, avg_shots_per_weapon1, total_missed_per_weapon1 = run_simulation_with_setup(
                num_ships=simulations,
                weapon_setup=setup1,
                ship_template=ship_template
            )
            
            avg_time2, avg_shots_per_weapon2, total_missed_per_weapon2 = run_simulation_with_setup(
                num_ships=simulations,
                weapon_setup=setup2,
                ship_template=ship_template
            )
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Simulation Error", f"Error during simulation: {e}"))
            self.after(0, lambda: self.run_button.config(state="normal"))
            # Restore the original function
            simulation.core.simulate_battle_with_weapon_setup_tick_based = original_func
            return
            
        # Restore the original function
        simulation.core.simulate_battle_with_weapon_setup_tick_based = original_func

        # Build output
        lines = []
        lines.append("Simulation Results (Tick-Based):\n\n")
        
        # Setup 1 results
        lines.append(f"Setup 1 Results:\n")
        lines.append(f"  Average Time to Kill: {avg_time1:.2f}\n")
        
        # Per-weapon stats for Setup 1
        for weapon in setup1.weapons:
            key = weapon.key
            avg_shots = avg_shots_per_weapon1.get(key, 0)
            missed_shots = total_missed_per_weapon1.get(key, 0)
            
            if simulations > 0:
                avg_missed = missed_shots / simulations
                hit_rate = 100.0 * ((avg_shots - avg_missed) / avg_shots) if avg_shots > 0 else 0
            else:
                avg_missed = 0
                hit_rate = 0
                
            lines.append(f"  {key}:\n")
            lines.append(f"    Average Shots: {avg_shots:.2f}\n")
            lines.append(f"    Avg. Missed Shots: {avg_missed:.2f}\n")
            lines.append(f"    Hit Rate: {hit_rate:.2f}%\n")
        
        lines.append("\n")
        
        # Setup 2 results
        lines.append(f"Setup 2 Results:\n")
        lines.append(f"  Average Time to Kill: {avg_time2:.2f}\n")
        
        # Per-weapon stats for Setup 2
        for weapon in setup2.weapons:
            key = weapon.key
            avg_shots = avg_shots_per_weapon2.get(key, 0)
            missed_shots = total_missed_per_weapon2.get(key, 0)
            
            if simulations > 0:
                avg_missed = missed_shots / simulations
                hit_rate = 100.0 * ((avg_shots - avg_missed) / avg_shots) if avg_shots > 0 else 0
            else:
                avg_missed = 0
                hit_rate = 0
                
            lines.append(f"  {key}:\n")
            lines.append(f"    Average Shots: {avg_shots:.2f}\n")
            lines.append(f"    Avg. Missed Shots: {avg_missed:.2f}\n")
            lines.append(f"    Hit Rate: {hit_rate:.2f}%\n")
        
        lines.append("\n")

        # Compare times
        if avg_time1 and avg_time2:
            if avg_time1 < avg_time2:
                diff = avg_time2 - avg_time1
                pct = (diff / avg_time1) * 100
                lines.append(
                    f"Setup 1 destroyed the target {diff:.2f} seconds faster than Setup 2, "
                    f"representing a {pct:.2f}% reduction in kill time.\n"
                )
            else:
                diff = avg_time1 - avg_time2
                pct = (diff / avg_time2) * 100
                lines.append(
                    f"Setup 2 destroyed the target {diff:.2f} seconds faster than Setup 1, "
                    f"representing a {pct:.2f}% reduction in kill time.\n"
                )

        # Schedule UI update on main thread
        final_output = "".join(lines)
        self.after(0, self.display_results, final_output)

    def display_results(self, output: str):
        """
        Updates the output text area and re-enables the Run button.
        """
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", output)
        self.run_button.config(state="normal")


if __name__ == "__main__":
    app = SimulationGUI()
    app.mainloop()
