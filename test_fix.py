import random
from models.weapon import Weapon
from models.ship import Ship
from models.weapon_setup import WeaponSetup
from simulation.core import simulate_battle_with_weapon_setup_tick_based

# Set a fixed seed for reproducibility
random.seed(42)

# Load weapons from CSV
weapons = Weapon.from_csv("weapon_components.csv")

# Find our test weapons
disruptor = None
autocannon = None
for weapon in weapons:
    if weapon.key == "SMALL_DISRUPTOR_1":
        disruptor = weapon
    elif weapon.key == "SMALL_AUTOCANNON_1":
        autocannon = weapon

if not disruptor or not autocannon:
    print("Failed to find weapons!")
    exit(1)

# Create high-shield, low-hull ship
ship_template = Ship(
    armor=500,
    shields=10000,
    hull=500,
    evasion=0,
    shield_hard=0,
    armor_hard=0,
)

# Show weapon stats
print("Disruptor stats:")
print(f"  Damage: {disruptor.min_damage}-{disruptor.max_damage}")
print(f"  Shield mod: {disruptor.shield_mod}")
print(f"  Armor mod: {disruptor.armor_mod}")
print(f"  Shield penetration: {disruptor.shield_penetration}")
print(f"  Armor penetration: {disruptor.armor_penetration}")
print(f"  Cooldown: {disruptor.cooldown}")

print("\nAutocannon stats:")
print(f"  Damage: {autocannon.min_damage}-{autocannon.max_damage}")
print(f"  Shield mod: {autocannon.shield_mod}")
print(f"  Armor mod: {autocannon.armor_mod}")
print(f"  Shield penetration: {autocannon.shield_penetration}")
print(f"  Armor penetration: {autocannon.armor_penetration}")
print(f"  Cooldown: {autocannon.cooldown}")

# Create weapon setups
setup_disruptor = WeaponSetup("Disruptor")
setup_disruptor.add_weapon(disruptor)

setup_autocannon = WeaponSetup("Autocannon")
setup_autocannon.add_weapon(autocannon)

# Create fresh ship copies for simulation
ship_disruptor = Ship(
    armor=ship_template.armor,
    shields=ship_template.shields,
    hull=ship_template.hull,
    evasion=ship_template.evasion,
    shield_hard=ship_template.shield_hard,
    armor_hard=ship_template.armor_hard,
)

ship_autocannon = Ship(
    armor=ship_template.armor,
    shields=ship_template.shields,
    hull=ship_template.hull,
    evasion=ship_template.evasion,
    shield_hard=ship_template.shield_hard,
    armor_hard=ship_template.armor_hard,
)

# Run simulations
print("\nRunning simulations...")
disruptor_time, disruptor_shots, disruptor_misses = simulate_battle_with_weapon_setup_tick_based(
    setup_disruptor,
    ship_disruptor
)

autocannon_time, autocannon_shots, autocannon_misses = simulate_battle_with_weapon_setup_tick_based(
    setup_autocannon,
    ship_autocannon
)

# Print results
print(f"\nDisruptor battle time: {disruptor_time:.2f} seconds")
print(f"Disruptor shots: {disruptor_shots[disruptor.key]}")
print(f"Disruptor misses: {disruptor_misses[disruptor.key]}")
print(f"Ship state after: Shields={ship_disruptor.shields:.2f}, Armor={ship_disruptor.armor:.2f}, Hull={ship_disruptor.hull:.2f}")

print(f"\nAutocannon battle time: {autocannon_time:.2f} seconds")
print(f"Autocannon shots: {autocannon_shots[autocannon.key]}")
print(f"Autocannon misses: {autocannon_misses[autocannon.key]}")
print(f"Ship state after: Shields={ship_autocannon.shields:.2f}, Armor={ship_autocannon.armor:.2f}, Hull={ship_autocannon.hull:.2f}")

# Comparison
if disruptor_time < autocannon_time:
    print(f"\nDisruptor was {(autocannon_time/disruptor_time):.2f}x faster than Autocannon!")
else:
    print(f"\nAutocannon was {(disruptor_time/autocannon_time):.2f}x faster than Disruptor!") 