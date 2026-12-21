"""

OBC  Thermal model

"""

import config

class Obc:

    def __init__(self) -> None:
        self.obc_temp: float = 15.0 #[deg C]


    def step(self, now, dt, sunlit) -> None:
        obc_eq = config.OBC_EQ_TEMP_SUNLIT if sunlit else config.OBC_EQ_TEMP_ECLIPSE
        self.obc_temp += (obc_eq - self.obc_temp) * dt / config.OBC_TAU