"""
Payload model onboard the satellite

"""
import config

class Payload:
    def __init__(self) -> None:
        self.camera_on: bool = 0              # camera status [OFF when istance is first created]
        self.det_temp: float = 15.0     # camera detector temperature [C]
        self.img_count: int = 0         # image taken counter
        self.last_img_id: int = 0       # id of last taken image

    def step(self, now, dt, sw) -> None:
        self.camera_on = (sw >> 0) & 1 # reports camera status from the EPS Switch
        det_eq = config.DET_EQ_TEMP_ON if self.camera_on else config.DET_EQ_TEMP_OFF
        self.det_temp += (det_eq - self.det_temp) * dt / config.DET_TAU