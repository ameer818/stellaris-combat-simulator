import argparse
import sys
import logging

from models.weapon import Weapon
from models.ship import Ship
from models.weapon_setup import WeaponSetup
from simulation.core import run_simulation_with_setup

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Simulate and compare weapon setups in a single-threaded battle."
    )
    parser.add_argument(
        "--csv",
        type=str,
        required=True,
        help="Path to the weapon components CSV file.",
    )
    parser.add_argument(
        "--setup1",
        type=str,
        nargs='+',
        required=True,
        help="Keys for the first setup's weapons to simulate (space-separated).",
    )
    parser.add_argument(
        "--setup2",
        type=str,
        nargs='+',
        required=True, 
        help="Keys for the second setup's weapons to simulate (space-separated).",
    )
    parser.add_argument(
        "--simulations",
        type=int,
        required=True,
        help="Number of simulations to run for each setup.",
    )
    parser.add_argument(
        "--evasion",
        type=float,
        default=0.1,
        help="Evasion value for the target ship.",
    )
    args = parser.parse_args()
    
    print(f"Using CSV file: {args.csv}")
    print(f"Setup 1 weapons: {', '.join(args.setup1)}")
    print(f"Setup 2 weapons: {', '.join(args.setup2)}") 
    print(f"Number of simulations: {args.simulations}")
    print(f"Target evasion: {args.evasion}")
    
    return args


def main():
    args = parse_arguments()

    # Load the CSV file and retrieve the weapons.
    weapons = Weapon.from_csv(args.csv)
    
    # Create the first weapon setup
    setup1 = WeaponSetup("Setup 1")
    for weapon_key in args.setup1:
        weapon = Weapon.find_weapon_by_key(weapons, weapon_key)
        if not weapon:
            logging.error(f"Weapon {weapon_key} not found in {args.csv}!")
            raise ValueError(f"Weapon {weapon_key} not found in {args.csv}!")
        setup1.add_weapon(weapon)
    
    # Create the second weapon setup
    setup2 = WeaponSetup("Setup 2")
    for weapon_key in args.setup2:
        weapon = Weapon.find_weapon_by_key(weapons, weapon_key)
        if not weapon:
            logging.error(f"Weapon {weapon_key} not found in {args.csv}!")
            raise ValueError(f"Weapon {weapon_key} not found in {args.csv}!")
        setup2.add_weapon(weapon)

    # Define the target ship template
    ship_template = Ship(
        armor=500,
        shields=10000,
        hull=500,
        evasion=args.evasion,
        shield_hard=0,
        armor_hard=0,
    )

    num_simulations = args.simulations

    # Run simulations for each setup
    avg_time1, avg_shots1, total_missed1 = run_simulation_with_setup(
        num_ships=num_simulations,
        weapon_setup=setup1,
        ship_template=ship_template,
    )

    avg_time2, avg_shots2, total_missed2 = run_simulation_with_setup(
        num_ships=num_simulations,
        weapon_setup=setup2,
        ship_template=ship_template,
    )

    # Display raw simulation results for Setup 1
    print("\nSimulation Results (Single-Thread):")
    print(f"Setup 1 - Average Time: {avg_time1:.2f}")
    
    total_shots1 = 0
    total_misses1 = 0
    
    for weapon in setup1.weapons:
        key = weapon.key
        avg_shot = avg_shots1.get(key, 0)
        total_missed = total_missed1.get(key, 0)
        avg_missed = total_missed / num_simulations if num_simulations > 0 else 0
        hit_rate = 100 * ((avg_shot - avg_missed) / avg_shot) if avg_shot > 0 else 0
        
        print(f"  {key} - Average Shots: {avg_shot:.2f}, "
              f"Avg. Missed Shots: {avg_missed:.2f}, "
              f"Hit Rate: {hit_rate:.2f}%")
        
        total_shots1 += avg_shot
        total_misses1 += avg_missed
    
    setup1_hit_rate = 100 * ((total_shots1 - total_misses1) / total_shots1) if total_shots1 > 0 else 0
    print(f"  Overall - Total Shots: {total_shots1:.2f}, "
          f"Total Misses: {total_misses1:.2f}, "
          f"Hit Rate: {setup1_hit_rate:.2f}%")
    
    # Display raw simulation results for Setup 2
    print(f"\nSetup 2 - Average Time: {avg_time2:.2f}")
    
    total_shots2 = 0
    total_misses2 = 0
    
    for weapon in setup2.weapons:
        key = weapon.key
        avg_shot = avg_shots2.get(key, 0)
        total_missed = total_missed2.get(key, 0)
        avg_missed = total_missed / num_simulations if num_simulations > 0 else 0
        hit_rate = 100 * ((avg_shot - avg_missed) / avg_shot) if avg_shot > 0 else 0
        
        print(f"  {key} - Average Shots: {avg_shot:.2f}, "
              f"Avg. Missed Shots: {avg_missed:.2f}, "
              f"Hit Rate: {hit_rate:.2f}%")
        
        total_shots2 += avg_shot
        total_misses2 += avg_missed
    
    setup2_hit_rate = 100 * ((total_shots2 - total_misses2) / total_shots2) if total_shots2 > 0 else 0
    print(f"  Overall - Total Shots: {total_shots2:.2f}, "
          f"Total Misses: {total_misses2:.2f}, "
          f"Hit Rate: {setup2_hit_rate:.2f}%")
    
    print()

    # Compare average time.
    if avg_time1:
        time_difference = abs(avg_time2 - avg_time1)
        time_percent_diff = (time_difference / avg_time1) * 100
        if avg_time1 < avg_time2:
            print(f"Setup 1 is {time_percent_diff:.2f}% faster than Setup 2.")
        else:
            print(f"Setup 2 is {time_percent_diff:.2f}% faster than Setup 1.")
    else:
        print("Error: Average time for Setup 1 is zero; cannot compute percentage difference.")


if __name__ == "__main__":
    main()