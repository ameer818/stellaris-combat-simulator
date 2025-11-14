from typing import List, Dict, Optional
from models.weapon import Weapon

class WeaponSetup:
    """
    Represents a collection of weapons with their respective modifiers.
    """
    def __init__(self, name: str = ""):
        self.name = name
        self.weapons: List[Weapon] = []
        self.tracking_offsets: Dict[str, float] = {}
        self.weapon_mods: Dict[str, float] = {}
        self.hit_bonuses: Dict[str, float] = {}
    
    def add_weapon(self, 
                  weapon: Weapon, 
                  tracking_offset: float = 0.0, 
                  weapon_mod: float = 1.0, 
                  hit_bonus: float = 0.0) -> None:
        """
        Add a weapon to the setup with its modifiers.
        """
        self.weapons.append(weapon)
        self.tracking_offsets[weapon.key] = tracking_offset
        self.weapon_mods[weapon.key] = weapon_mod
        self.hit_bonuses[weapon.key] = hit_bonus
    
    def get_weapon_by_index(self, index: int) -> Optional[Weapon]:
        """
        Get a weapon by its index in the setup.
        """
        if 0 <= index < len(self.weapons):
            return self.weapons[index]
        return None
    
    def remove_weapon_by_index(self, index: int) -> bool:
        """
        Remove a weapon by its index in the setup.
        Returns True if successful, False otherwise.
        """
        if 0 <= index < len(self.weapons):
            weapon = self.weapons.pop(index)
            self.tracking_offsets.pop(weapon.key, None)
            self.weapon_mods.pop(weapon.key, None)
            self.hit_bonuses.pop(weapon.key, None)
            return True
        return False
    
    def get_weapon_count(self) -> int:
        """
        Returns the number of weapons in this setup.
        """
        return len(self.weapons)
    
    def clear(self) -> None:
        """
        Remove all weapons from this setup.
        """
        self.weapons.clear()
        self.tracking_offsets.clear()
        self.weapon_mods.clear()
        self.hit_bonuses.clear() 