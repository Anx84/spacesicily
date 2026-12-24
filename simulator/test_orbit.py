import config
from models.orbit import Orbit

if __name__ == '__main__':
    o = Orbit(config.SIM_START)
    print(o.sunlit, o.lat, o.lon, o.alt)