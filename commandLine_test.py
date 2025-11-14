"""
Unit tests for the command line interface in main.py.

This verifies:
  - Argument parsing: that default and custom arguments are correctly parsed.
  - Successful execution of main(): given a valid CSV and weapon lookups,
    the simulation runs and produces output.
  - Error handling when a requested weapon is not found.
  - Error propagation when CSV loading fails.
  
We simulate command-line arguments (sys.argv) and patch out heavy functions (CSV loading,
weapon lookup, simulation) to create tests.
"""

import unittest
from unittest.mock import patch, MagicMock
import sys
import io
import argparse
import logging

# Import the main functions from main.py
from main import parse_arguments, main
from models.weapon import Weapon
from models.ship import Ship
from models.weapon_setup import WeaponSetup
from simulation.core import run_simulation, run_simulation_with_setup


class TestCLIArgumentParsing(unittest.TestCase):
    def test_default_arguments(self):
        """
        Test that the default command-line arguments (as used in main.py)
        are correctly parsed.
        """
        test_args = [
            "program",
            "--csv", "weapon_components.csv",
            "--setup1", "MASS_ACCELERATOR_1",
            "--setup2", "ENERGY_TORPEDO_1",
            "--simulations", "10000",
            "--evasion", "0.1",
        ]
        with patch.object(sys, "argv", test_args):
            args = parse_arguments()
            self.assertEqual(args.csv, "weapon_components.csv")
            self.assertEqual(args.setup1, ["MASS_ACCELERATOR_1"])
            self.assertEqual(args.setup2, ["ENERGY_TORPEDO_1"])
            self.assertEqual(args.simulations, 10000)
            self.assertEqual(args.evasion, 0.1)

    def test_custom_arguments(self):
        """
        Test that custom command-line arguments are correctly parsed.
        """
        test_args = [
            "program",
            "--csv", "custom.csv",
            "--setup1", "CUSTOM_W1",
            "--setup2", "CUSTOM_W2",
            "--simulations", "5000",
            "--evasion", "0.15",
        ]
        with patch.object(sys, "argv", test_args):
            args = parse_arguments()
            self.assertEqual(args.csv, "custom.csv")
            self.assertEqual(args.setup1, ["CUSTOM_W1"])
            self.assertEqual(args.setup2, ["CUSTOM_W2"])
            self.assertEqual(args.simulations, 5000)
            self.assertAlmostEqual(args.evasion, 0.15)


class TestMainCLI(unittest.TestCase):
    @patch("main.run_simulation")
    @patch("models.weapon.Weapon.find_weapon_by_key")
    @patch("models.weapon.Weapon.from_csv")
    def test_main_success(self, mock_from_csv, mock_find_weapon_by_key, mock_run_simulation):
        """
        Test that main() runs successfully when valid weapons are provided.
        
        We patch:
          - CSV loading (Weapon.from_csv) to return two dummy weapons.
          - Weapon.find_weapon_by_key to return the correct weapon from that list.
          - run_simulation to simulate a simple simulation result.
          
        We then capture stdout and verify that the expected simulation output is printed.
        """
        # Create two dummy weapon objects
        weapon1 = Weapon("TEST_W1", 10, 20, 1, 1, 0.2, 0.2, 1, 2, 1, 0.9, 0.9)
        weapon2 = Weapon("TEST_W2", 15, 25, 1.1, 1.1, 0.3, 0.3, 1, 2, 1.2, 0.95, 0.95)
        mock_from_csv.return_value = [weapon1, weapon2]

        # Define find_weapon behavior: return matching weapon if key matches.
        def find_weapon(weapons, key):
            for w in weapons:
                if w.key == key:
                    return w
            return None

        mock_find_weapon_by_key.side_effect = find_weapon

        # Simulate a dummy simulation result: (average time, average shots, total missed)
        mock_run_simulation.return_value = (1.0, 2.0, 0)

        test_args = [
            "program",
            "--csv", "dummy.csv",
            "--setup1", "TEST_W1",
            "--setup2", "TEST_W2",
            "--simulations", "100",
            "--evasion", "0.1",
        ]
        with patch.object(sys, "argv", test_args):
            captured_output = io.StringIO()
            original_stdout = sys.stdout
            sys.stdout = captured_output
            try:
                main()
            except Exception as e:
                self.fail(f"main() raised an unexpected exception: {e}")
            finally:
                sys.stdout = original_stdout

            output = captured_output.getvalue()
            # Check that simulation results and weapon keys are in the output
            self.assertIn("Simulation Results (Single-Thread):", output)
            self.assertIn("TEST_W1", output)
            self.assertIn("TEST_W2", output)
            self.assertIn("Average Time: 1.00", output)

    @patch("models.weapon.Weapon.find_weapon_by_key")
    @patch("models.weapon.Weapon.from_csv")
    def test_main_missing_weapon(self, mock_from_csv, mock_find_weapon_by_key):
        """
        Test that main() raises a ValueError when a required weapon is not found.
        """
        # Return a list with only one weapon so the second lookup fails.
        weapon1 = Weapon("ONLY_W1", 10, 20, 1, 1, 0.2, 0.2, 1, 2, 1, 0.9, 0.9)
        mock_from_csv.return_value = [weapon1]

        def find_weapon(weapons, key):
            for w in weapons:
                if w.key == key:
                    return w
            return None

        mock_find_weapon_by_key.side_effect = find_weapon

        test_args = [
            "program",
            "--csv", "dummy.csv",
            "--setup1", "ONLY_W1",
            "--setup2", "MISSING_WEAPON",
            "--simulations", "100",
            "--evasion", "0.1",
        ]
        with patch.object(sys, "argv", test_args):
            with self.assertRaises(ValueError) as context:
                main()
            self.assertIn("Weapon MISSING_WEAPON not found in dummy.csv", str(context.exception))

    @patch("models.weapon.Weapon.from_csv", side_effect=Exception("CSV load error"))
    def test_main_csv_error(self, mock_from_csv):
        """
        Test that main() propagates an exception when CSV loading fails.
        """
        test_args = [
            "program",
            "--csv", "nonexistent.csv",
            "--setup1", "ANY",
            "--setup2", "ANY",
            "--simulations", "100",
            "--evasion", "0.1",
        ]
        with patch.object(sys, "argv", test_args):
            with self.assertRaises(Exception) as context:
                main()
            self.assertIn("CSV load error", str(context.exception))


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

    # Define the target ship
    ship_template = Ship(
        armor=4000,
        shields=4000,
        hull=2000,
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
