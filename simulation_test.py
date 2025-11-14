"""
Unit tests for the core simulation.

This verifies:
  - simulate_attack: that it computes correct damage values and handles both hit and miss scenarios.
  - simulate_battle: that the battle simulation stops when the ship's hull reaches 0.
  - run_simulation: that sequential simulations produce the correct averaged outcomes.
  - run_simulation_parallel: that parallel simulation processing yields consistent results and that helper functions properly reconstruct objects.

These tests use controlled randomness by patching.
"""

import unittest
from unittest.mock import patch
import random
import sys
import os

# Get parent directory
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "."))
# Add parent directory to path to import modules
sys.path.append(parent_dir)

from models.weapon import Weapon
from models.ship import Ship
from models.weapon_setup import WeaponSetup
from simulation.core import simulate_attack, simulate_battle, run_simulation
from simulation.core import simulate_battle_with_weapon_setup_tick_based
from simulation.core import run_simulation_with_setup
from simulation.parallel import (
    run_simulation_parallel,
    reconstruct_weapon,
    reconstruct_ship,
)


class TestSimulationCore(unittest.TestCase):
    def setUp(self):
        # Create a default weapon and ship for testing simulate_attack.
        self.weapon_miss = Weapon(
            key="TEST_MISS",
            min_damage=10,
            max_damage=10,
            shield_mod=1.0,
            armor_mod=1.0,
            shield_penetration=0.5,  # high value to not impact miss test
            armor_penetration=0.5,
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=0.5,  # moderate accuracy
            tracking=0.0,
        )
        self.ship_miss = Ship(
            armor=100,
            shields=100,
            hull=100,
            evasion=0.5,  # equal to weapon accuracy, so hit chance becomes very low (min 0.05)
            shield_hard=0,
            armor_hard=0,
        )
        self.weapon_hit = Weapon(
            key="TEST_HIT",
            min_damage=10,
            max_damage=10,
            shield_mod=1.0,
            armor_mod=1.0,
            shield_penetration=0.2,
            armor_penetration=0.2,
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,  # perfect accuracy so hit always
            tracking=0.0,
        )
        self.ship_hit = Ship(
            armor=100,
            shields=100,
            hull=100,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        
        # Add weapons for testing penetration
        self.disruptor = Weapon(
            key="DISRUPTOR_TEST",
            min_damage=10,
            max_damage=10,
            shield_mod=1.0,
            armor_mod=1.0,
            shield_penetration=1.0,  # 100% shield penetration
            armor_penetration=1.0,   # 100% armor penetration
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,
            tracking=0.0,
        )
        
        self.autocannon = Weapon(
            key="AUTOCANNON_TEST",
            min_damage=10,
            max_damage=10,
            shield_mod=1.5,    # 50% more damage to shields
            armor_mod=0.25,    # 75% less damage to armor
            shield_penetration=0.0,  # No penetration
            armor_penetration=0.0,   # No penetration
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,
            tracking=0.0,
        )

    @patch("random.random", return_value=1.0)
    def test_simulate_attack_miss(self, mock_rand):
        """
        Test that simulate_attack returns a miss (0 damage) when random.random indicates a miss.
        """
        initial_shields = self.ship_miss.shields
        initial_armor = self.ship_miss.armor
        initial_hull = self.ship_miss.hull

        # With random.random() returning 1.0 always, the attack will miss.
        dmg = simulate_attack(
            self.weapon_miss,
            self.ship_miss,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
        )

        # Verify damage tuple indicates a miss.
        self.assertEqual(dmg, (0.0, 0.0, 0.0))
        # And ensure that the ship's state is unchanged.
        self.assertEqual(self.ship_miss.shields, initial_shields)
        self.assertEqual(self.ship_miss.armor, initial_armor)
        self.assertEqual(self.ship_miss.hull, initial_hull)

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_simulate_attack_hit(self, mock_rand, mock_uniform):
        """
        Test that simulate_attack computes proper damage values when the attack hits.
        Expected behavior:
          - base_damage = 10 (from patched uniform)
          - Shield step: shield_damage = 10, effective_shield_pen = 0.2, so
            penetrating_damage = 10 * 0.2 = 2; absorbed = min(10-2, 100)=8,
            leaving shields = 92.
          - Armor step: residual_damage = 10-8=2; armor_damage = 2,
            effective_armor_pen = 0.2, so penetrating_damage = 2*0.2 = 0.4; absorbed = min(2-0.4, 100)=1.6,
            leaving armor = 98.4.
          - Hull step: hull_damage = min(0.4, 100)=0.4; leaving hull = 99.6.
        """
        # Clone the ship to check its state after the call.
        test_ship = Ship(
            armor=self.ship_hit.armor,
            shields=self.ship_hit.shields,
            hull=self.ship_hit.hull,
            evasion=self.ship_hit.evasion,
            shield_hard=self.ship_hit.shield_hard,
            armor_hard=self.ship_hit.armor_hard,
        )
        dmg = simulate_attack(
            self.weapon_hit,
            test_ship,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
        )
        expected_dmg = (10.0, 2.0, 0.4)
        # Test returned damage values.
        self.assertAlmostEqual(dmg[0], expected_dmg[0])
        self.assertAlmostEqual(dmg[1], expected_dmg[1])
        self.assertAlmostEqual(dmg[2], expected_dmg[2])
        # Verify ship state is updated accordingly.
        self.assertAlmostEqual(test_ship.shields, 92.0)
        self.assertAlmostEqual(test_ship.armor, 98.4)
        self.assertAlmostEqual(test_ship.hull, 99.6)

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_simulate_battle(self, mock_rand, mock_uniform):
        """
        Test that a battle simulation stops when the ship's hull reaches 0.
        
        Using a ship with shields and armor, and a weapon that always hits for 10 damage,
        the simulation should continue until the hull is depleted, even if shields and armor remain.
        With 5 hull HP and 10 damage per hit, it should take 1 attack cycle to destroy the ship.
        """
        # Create a ship template with lots of shields/armor but low hull
        ship_template = Ship(
            armor=1000,
            shields=1000,
            hull=5,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        # Use a weapon with perfect accuracy and full penetration
        weapon = Weapon(
            key="BATTLE_TEST",
            min_damage=10,
            max_damage=10,
            shield_mod=1.0,
            armor_mod=1.0,
            shield_penetration=1.0,  # Full penetration
            armor_penetration=1.0,   # Full penetration
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,
            tracking=0.0,
        )
        # Expected cycle cooldown = (1 + ((1+1)/2)) / 10 = (1+1)/10 = 0.2 since avg_wind = 1.
        result = simulate_battle(
            weapon,
            ship_template,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
            attacks_per_cycle=1,
        )
        expected = (0.2, 1, 0)  # One cycle to destroy hull, no misses
        self.assertAlmostEqual(result[0], expected[0])
        self.assertEqual(result[1], expected[1])
        self.assertEqual(result[2], expected[2])

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_run_simulation(self, mock_rand, mock_uniform):
        """
        Test the sequential run_simulation function.
        
        Verifies:
          - With num_ships=0, the results are all zero.
          - With num_ships > 0 and controlled outcomes,
            the averaged metrics match the individual battle outcome.
        """
        # Test with zero ships.
        result_zero = run_simulation(
            num_ships=0,
            weapon=self.weapon_hit,
            ship_template=self.ship_hit,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
            attacks_per_cycle=1,
        )
        self.assertEqual(result_zero, (0.0, 0.0, 0))
        
        # For controlled simulation, use a ship template with shields and armor eliminated.
        ship_template = Ship(
            armor=0,
            shields=0,
            hull=20,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        # With our controlled weapon_hit, simulate_battle returns (0.2, 1, 0) per ship.
        result = run_simulation(
            num_ships=3,
            weapon=self.weapon_hit,
            ship_template=ship_template,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
            attacks_per_cycle=1,
        )
        # Averages should match the single battle outcome.
        expected_avg_time = 0.2
        expected_avg_shots = 1.0
        expected_total_missed = 0
        self.assertAlmostEqual(result[0], expected_avg_time)
        self.assertAlmostEqual(result[1], expected_avg_shots)
        self.assertEqual(result[2], expected_total_missed)

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_disruptor_penetration(self, mock_rand, mock_uniform):
        """
        Test that disruptors with 100% penetration properly bypass shields and armor.
        This should result in shields and armor being unchanged, and all damage 
        going straight to hull without being affected by shield_mod or armor_mod.
        """
        # Create ship with high shield, high armor, low hull
        test_ship = Ship(
            armor=1000,
            shields=1000,
            hull=100,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        
        # Create a disruptor with different shield and armor mods to test
        # that these modifiers do NOT affect damage that penetrates through
        special_disruptor = Weapon(
            key="SPECIAL_DISRUPTOR",
            min_damage=10,
            max_damage=10,
            shield_mod=1.5,     # 50% more damage vs shields (should not affect penetration)
            armor_mod=0.5,      # 50% less damage vs armor (should not affect penetration)
            shield_penetration=1.0,  # 100% shield penetration
            armor_penetration=1.0,   # 100% armor penetration
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,
            tracking=0.0,
        )
        
        # Special disruptor should directly damage hull with base damage, 
        # shield_mod and armor_mod should only affect the reported damage values
        dmg = simulate_attack(
            special_disruptor,
            test_ship,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
        )
        
        # Verify that shields and armor are unchanged
        self.assertAlmostEqual(test_ship.shields, 1000.0)
        self.assertAlmostEqual(test_ship.armor, 1000.0)
        # Hull damage should be equal to the base damage (10) since modifiers don't affect penetration
        self.assertAlmostEqual(test_ship.hull, 90.0)  # 100 - 10 = 90
        
        # The returned damage tuple should reflect the modified damage values for reporting
        # but the actual damage to hull should be the base damage
        self.assertAlmostEqual(dmg[0], 15.0)  # Shield damage (10 * 1.5)
        self.assertAlmostEqual(dmg[1], 5.0)   # Armor damage (10 * 0.5)
        self.assertAlmostEqual(dmg[2], 10.0)  # Hull damage (base damage)

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_autocannon_vs_shields(self, mock_rand, mock_uniform):
        """
        Test that autocannons with high shield damage but no penetration 
        properly damage shields without penetrating.
        """
        # Create ship with shields
        test_ship = Ship(
            armor=100,
            shields=100,
            hull=100,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        
        # Autocannon should deal boosted damage to shields, but not penetrate
        dmg = simulate_attack(
            self.autocannon,
            test_ship,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
        )
        
        # Verify that shields took damage, hull and armor unchanged
        self.assertAlmostEqual(test_ship.shields, 100 - 15.0)  # 10 * 1.5 = 15
        self.assertAlmostEqual(test_ship.armor, 100.0)
        self.assertAlmostEqual(test_ship.hull, 100.0)
        
        # The returned damage tuple should reflect only shield damage
        self.assertAlmostEqual(dmg[0], 15.0)  # Shield damage (10 * 1.5)
        self.assertAlmostEqual(dmg[1], 0.0)   # No armor damage
        self.assertAlmostEqual(dmg[2], 0.0)   # No hull damage

    @patch("random.uniform", return_value=10.0)
    @patch("random.random", return_value=0.0)
    def test_disruptor_vs_autocannon(self, mock_rand, mock_uniform):
        """
        Tests that a disruptor defeats a ship with high shields faster than an autocannon
        when both do the same base damage, since the disruptor bypasses shields.
        """
        # Create a high-shield, low-hull ship
        test_ship_disruptor = Ship(
            armor=100,
            shields=1000,
            hull=30,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        
        test_ship_autocannon = Ship(
            armor=100,
            shields=1000,
            hull=30,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )
        
        # Create weapon setups
        setup_disruptor = WeaponSetup("Disruptor")
        setup_disruptor.add_weapon(self.disruptor)
        
        setup_autocannon = WeaponSetup("Autocannon")
        setup_autocannon.add_weapon(self.autocannon)
        
        # Run the simulation
        disruptor_time, _, _ = simulate_battle_with_weapon_setup_tick_based(
            setup_disruptor,
            test_ship_disruptor
        )
        
        autocannon_time, _, _ = simulate_battle_with_weapon_setup_tick_based(
            setup_autocannon,
            test_ship_autocannon
        )
        
        # Disruptor should be faster since it bypasses shields and directly damages hull
        self.assertLess(disruptor_time, autocannon_time)


class TestSimulationParallel(unittest.TestCase):
    def setUp(self):
        """
        Prepare a deterministic weapon and ship template for parallel simulation.
        
        The chosen parameters guarantee that each battle (run with 1 attack/cycle)
        returns (0.2, 1, 0) as computed in the core simulation.
        """
        # Weapon: perfect accuracy and fixed damage.
        self.weapon = Weapon(
            key="PARALLEL_TEST",
            min_damage=10,
            max_damage=10,
            shield_mod=1.0,
            armor_mod=1.0,
            shield_penetration=0.0,
            armor_penetration=0.0,
            min_wind=1,
            max_wind=1,
            cooldown=1,
            accuracy=1.0,
            tracking=0.0,
        )
        # Ship with no shields or armor.
        self.ship_template = Ship(
            armor=0,
            shields=0,
            hull=20,
            evasion=0.0,
            shield_hard=0,
            armor_hard=0,
        )

    def test_run_simulation_parallel_deterministic(self):
        """
        Test the parallel simulation execution.
        
        With controlled weapon and ship parameters, each battle should yield
        (0.2, 1, 0). This test verifies that it works as expected.
        """
        num_ships = 10
        processes = 2
        
        result = run_simulation_parallel(
            num_ships=num_ships,
            weapon=self.weapon,
            ship_template=self.ship_template,
            chance_to_hit_bonus=0.0,
            weapon_mod=1.0,
            tracking_offset=0.0,
            attacks_per_cycle=1,
            processes=processes,
        )
        # Since each simulation returns (0.2, 1, 0), the overall averages should match.
        expected_avg_time = 0.2
        expected_avg_shots = 1.0
        expected_total_missed = 0
        
        self.assertAlmostEqual(result[0], expected_avg_time)
        self.assertAlmostEqual(result[1], expected_avg_shots)
        self.assertEqual(result[2], expected_total_missed)

    def test_reconstruct_helpers(self):
        """
        Test that reconstruct_weapon and reconstruct_ship correctly rebuild
        objects from dictionary representations.
        """
        weapon_args = {
            "key": "RECON_WEAP",
            "min_damage": 15,
            "max_damage": 25,
            "shield_mod": 1.2,
            "armor_mod": 0.8,
            "shield_penetration": 0.3,
            "armor_penetration": 0.4,
            "min_wind": 1,
            "max_wind": 2,
            "cooldown": 1.5,
            "accuracy": 0.95,
            "tracking": 0.1,
        }
        ship_args = {
            "armor": 500,
            "shields": 600,
            "hull": 300,
            "evasion": 0.15,
            "shield_hard": 10,
            "armor_hard": 5,
        }
        reconstructed_weapon = reconstruct_weapon(weapon_args)
        reconstructed_ship = reconstruct_ship(ship_args)
        
        # Verify the reconstructed weapon.
        self.assertEqual(reconstructed_weapon.key, weapon_args["key"])
        self.assertEqual(reconstructed_weapon.min_damage, weapon_args["min_damage"])
        self.assertEqual(reconstructed_weapon.max_damage, weapon_args["max_damage"])
        self.assertEqual(reconstructed_weapon.shield_mod, weapon_args["shield_mod"])
        self.assertEqual(reconstructed_weapon.armor_mod, weapon_args["armor_mod"])
        self.assertEqual(reconstructed_weapon.shield_penetration, weapon_args["shield_penetration"])
        self.assertEqual(reconstructed_weapon.armor_penetration, weapon_args["armor_penetration"])
        self.assertEqual(reconstructed_weapon.min_wind, weapon_args["min_wind"])
        self.assertEqual(reconstructed_weapon.max_wind, weapon_args["max_wind"])
        self.assertEqual(reconstructed_weapon.cooldown, weapon_args["cooldown"])
        self.assertEqual(reconstructed_weapon.accuracy, weapon_args["accuracy"])
        self.assertEqual(reconstructed_weapon.tracking, weapon_args["tracking"])
        
        # Verify the reconstructed ship.
        self.assertEqual(reconstructed_ship.armor, ship_args["armor"])
        self.assertEqual(reconstructed_ship.shields, ship_args["shields"])
        self.assertEqual(reconstructed_ship.hull, ship_args["hull"])
        self.assertEqual(reconstructed_ship.evasion, ship_args["evasion"])
        self.assertEqual(reconstructed_ship.shield_hard, ship_args["shield_hard"])
        self.assertEqual(reconstructed_ship.armor_hard, ship_args["armor_hard"])


if __name__ == "__main__":
    unittest.main()
