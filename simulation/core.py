import random
from typing import Tuple, List, Dict

from models.ship import Ship
from models.weapon import Weapon
from models.weapon_setup import WeaponSetup

def simulate_attack(
    weapon: Weapon,
    ship: Ship,
    chance_to_hit_bonus: float = 0.0,
    weapon_mod: float = 1.0,
    tracking_offset: float = 0.0,
) -> Tuple[float, float, float]:
    """
    Simulates a single attack from 'weapon' on 'ship'.
    Returns (shield_damage, armor_damage, hull_damage).
    no weapon does no damage upon hit, so no damage can be treated as a miss.
    """
    base_damage = random.uniform(weapon.min_damage, weapon.max_damage) * weapon_mod

    # Effective hit chance
    hit_chance = max(
        0.05,
        min(1.0, weapon.accuracy + chance_to_hit_bonus)
        - max(0.0, ship.evasion - (weapon.tracking + tracking_offset))
    )
    if random.random() > hit_chance:
        return (0.0, 0.0, 0.0)  # Missed attack

    # Effective penetration
    effective_shield_pen = max(weapon.shield_penetration - ship.shield_hard, 0.0)
    effective_armor_pen = max(weapon.armor_penetration - ship.armor_hard, 0.0)

    # Shield layer
    if ship.shields > 0:
        shield_damage = base_damage * weapon.shield_mod
        
        # If shield penetration is 1.0 (100%), all damage bypasses shields directly
        if effective_shield_pen >= 1.0:
            penetrating_damage = shield_damage
            absorbed_damage = 0.0
            # When fully penetrating, pass the unmodified base damage to the next layer
            residual_damage = base_damage
        else:
            penetrating_damage = shield_damage * effective_shield_pen
            absorbed_damage = min(shield_damage - penetrating_damage, ship.shields)
            residual_damage = shield_damage - absorbed_damage
        
        ship.shields -= absorbed_damage
    else:
        shield_damage = 0.0
        residual_damage = base_damage

    # Armor layer
    if ship.armor > 0 and residual_damage > 0:
        armor_damage = residual_damage * weapon.armor_mod
        
        # If armor penetration is 1.0 (100%), all damage bypasses armor directly
        if effective_armor_pen >= 1.0:
            penetrating_damage = armor_damage
            absorbed_damage = 0.0
            # When fully penetrating, pass the unmodified residual damage to hull
            residual_damage = residual_damage  # Keep the incoming residual_damage
        else:
            penetrating_damage = armor_damage * effective_armor_pen
            absorbed_damage = min(armor_damage - penetrating_damage, ship.armor)
            residual_damage = armor_damage - absorbed_damage
        
        ship.armor -= absorbed_damage
    else:
        armor_damage = 0.0
        if ship.armor <= 0:
            # If no armor, we should use base damage
            residual_damage = base_damage

    # Hull layer
    hull_damage = 0.0
    if ship.hull > 0:
        hull_damage = min(residual_damage, ship.hull)
        ship.hull -= hull_damage

    return (shield_damage, armor_damage, hull_damage)


def simulate_battle_with_weapon_setup_tick_based(
    weapon_setup: WeaponSetup,
    ship: Ship,
    tick_interval: float = 0.1
) -> Tuple[float, Dict[str, int], Dict[str, int]]:
    """
    Simulates a battle using a weapon setup (multiple weapons) with a tick-based approach
    similar to Stellaris, where all weapons are processed each tick.
    
    Args:
        weapon_setup: Collection of weapons to use
        ship: Target ship to attack
        tick_interval: Size of each simulation tick in time units
        
    Returns:
        total_time: Total battle time
        shots_per_weapon: Number of shots fired by each weapon
        misses_per_weapon: Number of missed shots for each weapon
    """
    total_time = 0.0
    shots_per_weapon = {w.key: 0 for w in weapon_setup.weapons}
    misses_per_weapon = {w.key: 0 for w in weapon_setup.weapons}
    
    # Initialize cooldown for each weapon
    # In Stellaris, weapons start with a random windup time between min_wind and max_wind
    weapon_cooldowns = {}
    for weapon in weapon_setup.weapons:
        # Initial windup is random between min and max
        initial_windup = random.uniform(weapon.min_wind, weapon.max_wind) / 10.0
        weapon_cooldowns[weapon.key] = initial_windup
    
    # Process combat in ticks until ship is destroyed
    while ship.hull > 0:
        # Increment time by one tick
        total_time += tick_interval
        
        # Process each weapon in this tick
        for weapon in weapon_setup.weapons:
            # Reduce cooldown by the tick interval
            weapon_cooldowns[weapon.key] -= tick_interval
            
            # Check if weapon is ready to fire
            if weapon_cooldowns[weapon.key] <= 0:
                # Get weapon modifiers
                tracking_offset = weapon_setup.tracking_offsets[weapon.key]
                weapon_mod = weapon_setup.weapon_mods[weapon.key]
                hit_bonus = weapon_setup.hit_bonuses[weapon.key]
                
                # Fire the weapon
                shield_dmg, armor_dmg, hull_dmg = simulate_attack(
                    weapon,
                    ship,
                    hit_bonus,
                    weapon_mod,
                    tracking_offset
                )
                
                shots_per_weapon[weapon.key] += 1
                if (shield_dmg, armor_dmg, hull_dmg) == (0.0, 0.0, 0.0):
                    misses_per_weapon[weapon.key] += 1
                
                # Reset cooldown to weapon's base cooldown time
                weapon_cooldowns[weapon.key] = weapon.cooldown / 10.0
                
                # If ship is destroyed, exit combat loop
                if ship.hull <= 0:
                    break
        
        # Check if ship is destroyed or can't be damaged further
        if ship.hull <= 0:
            break
    
    return (total_time, shots_per_weapon, misses_per_weapon)


def run_simulation_with_setup(
    num_ships: int,
    weapon_setup: WeaponSetup,
    ship_template: Ship,
) -> Tuple[float, Dict[str, float], Dict[str, int]]:
    """
    Runs multiple single-threaded battles with a weapon setup.
    Returns (avg_time, avg_shots_per_weapon, total_missed_per_weapon).
    """
    total_time = 0.0
    total_shots_per_weapon = {w.key: 0 for w in weapon_setup.weapons}
    total_missed_per_weapon = {w.key: 0 for w in weapon_setup.weapons}
    
    for _ in range(num_ships):
        # Fresh copy of the ship
        ship = Ship(
            armor=ship_template.armor,
            shields=ship_template.shields,
            hull=ship_template.hull,
            evasion=ship_template.evasion,
            shield_hard=ship_template.shield_hard,
            armor_hard=ship_template.armor_hard,
        )
        
        # Use the tick-based simulation
        battle_time, shots_per_weapon, misses_per_weapon = simulate_battle_with_weapon_setup_tick_based(
            weapon_setup,
            ship
        )
        
        total_time += battle_time
        
        for weapon_key in shots_per_weapon:
            total_shots_per_weapon[weapon_key] += shots_per_weapon[weapon_key]
            total_missed_per_weapon[weapon_key] += misses_per_weapon[weapon_key]
    
    avg_time = total_time / num_ships if num_ships > 0 else 0.0
    avg_shots_per_weapon = {
        key: total_shots_per_weapon[key] / num_ships if num_ships > 0 else 0.0
        for key in total_shots_per_weapon
    }
    
    return (avg_time, avg_shots_per_weapon, total_missed_per_weapon)


# Keep the old function for backward compatibility, but update it to use the tick-based approach
def simulate_battle(
    weapon: Weapon,
    ship: Ship,
    chance_to_hit_bonus: float = 0.0,
    weapon_mod: float = 1.0,
    tracking_offset: float = 0.0,
    attacks_per_cycle: int = 1,
) -> Tuple[float, int, int]:
    """
    Simulates a battle until 'ship' is destroyed or can't be damaged further.
    Returns (total_time, num_shots, num_missed).
    
    This function creates a single-weapon setup and uses the tick-based simulation.
    """
    setup = WeaponSetup("Single Weapon")
    setup.add_weapon(weapon, tracking_offset, weapon_mod, chance_to_hit_bonus)
    
    battle_time, shots_dict, misses_dict = simulate_battle_with_weapon_setup_tick_based(
        setup,
        ship
    )
    
    num_shots = shots_dict[weapon.key] if weapon.key in shots_dict else 0
    num_missed = misses_dict[weapon.key] if weapon.key in misses_dict else 0
    
    return battle_time, num_shots, num_missed


def run_simulation(
    num_ships: int,
    weapon: Weapon,
    ship_template: Ship,
    chance_to_hit_bonus: float = 0.0,
    weapon_mod: float = 1.0,
    tracking_offset: float = 0.0,
    attacks_per_cycle: int = 1,
):
    """
    Runs multiple single-threaded battles. 
    Returns (avg_time, avg_shots, total_missed).
    """
    # Create a WeaponSetup with a single weapon for compatibility
    setup = WeaponSetup("Single Weapon Setup")
    setup.add_weapon(weapon, tracking_offset, weapon_mod, chance_to_hit_bonus)
    
    avg_time, avg_shots_per_weapon, total_missed_per_weapon = run_simulation_with_setup(
        num_ships, setup, ship_template
    )
    
    # Extract the stats for the single weapon
    avg_shots = avg_shots_per_weapon[weapon.key] if weapon.key in avg_shots_per_weapon else 0.0
    total_missed = total_missed_per_weapon[weapon.key] if weapon.key in total_missed_per_weapon else 0
    
    return (avg_time, avg_shots, total_missed)


# Keep this function for backward compatibility, but it's no longer used in the main simulation
def simulate_battle_with_weapon_setup(
    weapon_setup: WeaponSetup,
    ship: Ship,
) -> Tuple[float, Dict[str, int], Dict[str, int]]:
    """
    Legacy function - no longer used directly.
    Simulates a battle using a weapon setup (multiple weapons) until 'ship' is destroyed.
    Returns (total_time, shots_per_weapon, misses_per_weapon).
    """
    return simulate_battle_with_weapon_setup_tick_based(weapon_setup, ship)
