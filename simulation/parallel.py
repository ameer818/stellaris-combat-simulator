import random
from typing import Tuple, Dict, List
from multiprocessing import cpu_count

from models.ship import Ship
from models.weapon import Weapon
from models.weapon_setup import WeaponSetup
from simulation.core import (
    simulate_battle, 
    simulate_battle_with_weapon_setup_tick_based,
    run_simulation_with_setup
)

# For backward compatibility, we keep these function signatures but
# redirect them to use the tick-based, non-parallel implementation
def run_simulation_parallel(
    num_ships: int,
    weapon: Weapon,
    ship_template: Ship,
    chance_to_hit_bonus: float = 0.0,
    weapon_mod: float = 1.0,
    tracking_offset: float = 0.0,
    attacks_per_cycle: int = 1,
    processes: int = None
) -> Tuple[float, float, int]:
    """
    Legacy function for backward compatibility.
    Now uses the tick-based simulation instead of parallel processing.
    """
    # Simply forward to the non-parallel implementation
    return run_simulation(
        num_ships=num_ships,
        weapon=weapon,
        ship_template=ship_template,
        chance_to_hit_bonus=chance_to_hit_bonus,
        weapon_mod=weapon_mod,
        tracking_offset=tracking_offset,
        attacks_per_cycle=attacks_per_cycle
    )


def run_simulation_parallel_with_setup(
    num_ships: int,
    weapon_setup: WeaponSetup,
    ship_template: Ship,
    processes: int = None
) -> Tuple[float, Dict[str, float], Dict[str, int]]:
    """
    Legacy function for backward compatibility.
    Now uses the tick-based simulation instead of parallel processing.
    """
    # Simply forward to the non-parallel implementation
    return run_simulation_with_setup(
        num_ships=num_ships,
        weapon_setup=weapon_setup,
        ship_template=ship_template
    )


def run_simulation(
    num_ships: int,
    weapon: Weapon,
    ship_template: Ship,
    chance_to_hit_bonus: float = 0.0,
    weapon_mod: float = 1.0,
    tracking_offset: float = 0.0,
    attacks_per_cycle: int = 1
) -> Tuple[float, float, int]:
    """
    Runs multiple simulations with a single weapon.
    Returns (avg_time, avg_shots, total_missed).
    """
    # Create a setup with a single weapon
    setup = WeaponSetup("Single Weapon Setup")
    setup.add_weapon(weapon, tracking_offset, weapon_mod, chance_to_hit_bonus)
    
    avg_time, avg_shots_per_weapon, total_missed_per_weapon = run_simulation_with_setup(
        num_ships=num_ships,
        weapon_setup=setup,
        ship_template=ship_template
    )
    
    # Extract the stats for the single weapon
    avg_shots = avg_shots_per_weapon[weapon.key] if weapon.key in avg_shots_per_weapon else 0.0
    total_missed = total_missed_per_weapon[weapon.key] if weapon.key in total_missed_per_weapon else 0
    
    return (avg_time, avg_shots, total_missed)


# The following functions are kept for backward compatibility,
# but they are no longer used in the simulation

def weapon_to_dict(weapon: Weapon) -> Dict:
    """
    Converts a Weapon to a dictionary.
    """
    return {
        "key": weapon.key,
        "min_damage": weapon.min_damage,
        "max_damage": weapon.max_damage,
        "shield_mod": weapon.shield_mod,
        "armor_mod": weapon.armor_mod,
        "shield_penetration": weapon.shield_penetration,
        "armor_penetration": weapon.armor_penetration,
        "min_wind": weapon.min_wind,
        "max_wind": weapon.max_wind,
        "cooldown": weapon.cooldown,
        "accuracy": weapon.accuracy,
        "tracking": weapon.tracking,
    }


def reconstruct_weapon(args: Dict) -> Weapon:
    """
    Reconstructs a Weapon from a dictionary.
    """
    return Weapon(
        key=args["key"],
        min_damage=args["min_damage"],
        max_damage=args["max_damage"],
        shield_mod=args["shield_mod"],
        armor_mod=args["armor_mod"],
        shield_penetration=args["shield_penetration"],
        armor_penetration=args["armor_penetration"],
        min_wind=args["min_wind"],
        max_wind=args["max_wind"],
        cooldown=args["cooldown"],
        accuracy=args["accuracy"],
        tracking=args["tracking"],
    )


def reconstruct_ship(args: Dict) -> Ship:
    """
    Reconstructs a Ship from a dictionary.
    """
    return Ship(
        armor=args["armor"],
        shields=args["shields"],
        hull=args["hull"],
        evasion=args["evasion"],
        shield_hard=args["shield_hard"],
        armor_hard=args["armor_hard"],
    )