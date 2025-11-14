class Ship:
    """
    Represents a ship with armor, shields, hull, etc.
    """
    def __init__(self, armor, shields, hull, evasion, shield_hard, armor_hard):
        self.armor = armor
        self.shields = shields
        self.hull = hull
        self.evasion = evasion
        self.shield_hard = shield_hard
        self.armor_hard = armor_hard
