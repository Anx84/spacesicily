"""

Satellite Communication model

"""

import config


class Comms:

    def __init__(self) -> None:
        self.uhf_rssi: float = -100.0               # [dBm] warning -110 critical -120
        self.uhf_temp: float = 20.0                 # [C] warning −10/+50, alarm −20/+60	
        self.sb_tx_on: bool = False                 # On during DONWLINK mode (S-band downlinking images)
        self.sb_temp: float = config.SB_EQ_TEMP_OFF # warning above 50, alarm above 60	
        self.sb_bytes_sent: int = 0                 # [kB] uint32
        self.sb_xfer_img: int = 0                   # Image being downlinked over S-band
        self.sb_xfer_pct: float = 0                 # [%] Transfer progress of current image
        self.ant_deployed: bool = True              # UHF antenna deployed state

    def step(self, now, dt, sw) -> None:
        self.sb_tx_on = (sw >> 1) & 1   # reports S-Band status from the EPS Switch
        sb_eq = config.SB_EQ_TEMP_ON if self.sb_tx_on else config.SB_EQ_TEMP_OFF
        self.sb_temp += (sb_eq - self.sb_temp) * dt / config.SB_TAU