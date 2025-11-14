import csv
import logging

class Weapon:
    """
    Represents a weapon with damage ranges, accuracy, tracking, etc.
    Also provides CSV loading and lookup by key.
    """
    def __init__(
        self,
        key: str,
        min_damage: float,
        max_damage: float,
        shield_mod: float,
        armor_mod: float,
        shield_penetration: float,
        armor_penetration: float,
        min_wind: float,
        max_wind: float,
        cooldown: float,
        accuracy: float,
        tracking: float,
    ):
        self.key = key
        self.min_damage = min_damage
        self.max_damage = max_damage
        self.shield_mod = shield_mod
        self.armor_mod = armor_mod
        self.shield_penetration = shield_penetration
        self.armor_penetration = armor_penetration
        self.min_wind = min_wind
        self.max_wind = max_wind
        self.cooldown = cooldown
        self.accuracy = accuracy
        self.tracking = tracking

    @classmethod
    def from_csv(cls, filename: str):
        """
        Loads a list of Weapon objects from a CSV file.
        Adjust indices below to match your CSV structure.
        """
        weapons = []
        with open(filename, "r", encoding="utf-8") as f:
            reader = csv.reader(f, delimiter=";")
            next(reader, None)  # skip header
            for row_num, row in enumerate(reader, start=2):  # start=2 because we skipped header
                if not row or row[0].startswith("#"):
                    continue
                try:
                    # Adapt these indices to your CSV columns.
                    key = row[0]
                    min_damage = float(row[3])
                    max_damage = float(row[4])
                    shield_mod = float(row[6])
                    armor_mod = float(row[8])
                    shield_penetration = float(row[7])
                    armor_penetration = float(row[9])
                    min_wind = float(row[10])
                    max_wind = float(row[11])
                    cooldown = float(row[12])
                    accuracy = float(row[14])
                    tracking = float(row[15])

                    weapon = cls(
                        key=key,
                        min_damage=min_damage,
                        max_damage=max_damage,
                        shield_mod=shield_mod,
                        armor_mod=armor_mod,
                        shield_penetration=shield_penetration,
                        armor_penetration=armor_penetration,
                        min_wind=min_wind,
                        max_wind=max_wind,
                        cooldown=cooldown,
                        accuracy=accuracy,
                        tracking=tracking,
                    )
                    weapons.append(weapon)
                except ValueError as e:
                    logging.error(f"Error processing weapon at row {row_num} in {filename}: {e}")
                    logging.debug(f"Problematic row content: {row}")
                    continue
        return weapons

    @classmethod
    def find_weapon_by_key(cls, weapons, key: str):
        """Returns the first weapon in 'weapons' whose .key matches 'key'."""
        for w in weapons:
            if w.key == key:
                return w
        return None
