"""
Onboard software (OBSW) of SpaceSicily-1.            *** ANDREA'S PART ***

This is the "brain": it receives TCs, decides what to do, and produces TM.
It reads and commands the models in `spacecraft`, never the other way round.

The three methods below are the whole contract with main.py; everything
else inside this file is up to you.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import config
import struct
import ccsds
from models import Spacecraft

# (service, subtype) pairs this onboard software can execute.
SUPPORTED = {
    (17, 1)   # TC_PING -> TM[17,2]
}

class OnboardSoftware:
    def __init__(self, spacecraft: Spacecraft):
        self.sc = spacecraft
        self.tm = ccsds.TmBuilder()
        self._outbox: list[bytes] = []   # TM packets waiting to be sent
        self._duetime_eps:     datetime = config.SIM_START + timedelta(seconds=config.HK_OFFSET_S["HK_EPS"])
        self._duetime_thermal: datetime = config.SIM_START + timedelta(seconds=config.HK_OFFSET_S["HK_THERMAL"])
        self._duetime_payload: datetime = config.SIM_START + timedelta(seconds=config.HK_OFFSET_S["HK_PAYLOAD"])
        self._duetime_comms:   datetime = config.SIM_START + timedelta(seconds=config.HK_OFFSET_S["HK_COMMS"])
        self._duetime_adcs:    datetime = config.SIM_START + timedelta(seconds=config.HK_OFFSET_S["HK_ADCS"])



    def handle_tc(self, raw: bytes, now: datetime) -> None:
        """Called once for every TC received.
          - parse it with ccsds.parse_tc(raw, config.TC_APID)
          - on TcError: queue TM[1,2] acceptance failure (request ID + error code)
          - otherwise: TM[1,1] acceptance success if tc.wants(ACK_ACCEPTANCE)
          - dispatch on (tc.service, tc.subtype); first one: (17, 1) -> TM[17,2]
          - TM[1,7] completion success if tc.wants(ACK_COMPLETION)
        """
        try:
            packet = ccsds.parse_tc(raw, config.TC_APID)
        except ccsds.TcError as err:
            data = err.request_id + struct.pack(">H", err.code)
            self._outbox.append(self.tm.build(config.APID["TC_VERIFICATION"],1, 2, data, now))
            return

        if (packet.service, packet.subtype) not in SUPPORTED:
            data=packet.request_id+struct.pack(">H", ccsds.TcError.UNKNOWN_COMMAND)
            self._outbox.append(self.tm.build(config.APID["TC_VERIFICATION"],1,2, data,now))
            return
        
        if packet.wants(ccsds.ACK_ACCEPTANCE):
            self._outbox.append(self.tm.build(config.APID["TC_VERIFICATION"],1, 1, packet.request_id, now))

        if packet.service == 17 and packet.subtype == 1:
            self._outbox.append(self.tm.build(config.APID["TC_VERIFICATION"],17, 2, b"",now))


        if packet.wants(ccsds.ACK_COMPLETION):
            self._outbox.append( self.tm.build(config.APID["TC_VERIFICATION"],1, 7, packet.request_id, now))
           

        

    def step(self, now: datetime, dt: float) -> None:
        """Called every tick after the models have advanced by dt seconds.

        TODO (week 1): send HK_EPS (TM[3,25], SID 1) every 10 s.
        Later: the other HK packets, mode manager, limit checks (PUS 12),
        event-actions (PUS 19), schedule (PUS 11), packet stores (PUS 15).
        """
        if now + timedelta(seconds=dt) >= self._duetime_eps:
            data = struct.pack(">B fffff ? f H B", config.HK_SID["HK_EPS"], 
                            self.sc.eps.batt_v, self.sc.eps.batt_i, self.sc.eps.batt_soc,
                            self.sc.eps.batt_t, self.sc.eps.sa_pwr,self.sc.eps.sunlit,
                            self.sc.eps.pwr_cons, self.sc.eps.sw_states, self.sc.eps.lcl_trips)
        
            self._outbox.append(self.tm.build(config.APID["HK_EPS"],3,25,data,now))
            self._duetime_eps += timedelta(seconds=config.HK_INTERVAL_S["HK_EPS"])

        if now + timedelta(seconds=dt) >= self._duetime_thermal:
            data_th = struct.pack(">B f ?", config.HK_SID["HK_THERMAL"], self.sc.thermal.panel_t, self.sc.thermal.heater)
            self._outbox.append(self.tm.build(config.APID["HK_THERMAL"],3,25,data_th,now))
            self._duetime_thermal += timedelta(seconds=config.HK_INTERVAL_S["HK_THERMAL"])

        if now + timedelta(seconds=dt) >= self._duetime_payload:
            data_pl = struct.pack(">B ? f H I", config.HK_SID["HK_PAYLOAD"], self.sc.payload.camera_on, self.sc.payload.det_temp,
                                  self.sc.payload.img_count, self.sc.payload.last_img_id)
            self._outbox.append(self.tm.build(config.APID["HK_PAYLOAD"],3,25,data_pl,now))
            self._duetime_payload += timedelta(seconds=config.HK_INTERVAL_S["HK_PAYLOAD"])

        if now + timedelta(seconds=dt) >= self._duetime_comms:
            data_cm = struct.pack(">B f f ? f I I f ?", config.HK_SID["HK_COMMS"], self.sc.comms.uhf_rssi, self.sc.comms.uhf_temp,
                                  self.sc.comms.sb_tx_on, self.sc.comms.sb_temp, self.sc.comms.sb_bytes_sent, self.sc.comms.sb_xfer_img,
                                      self.sc.comms.sb_xfer_pct, self.sc.comms.ant_deployed )
            self._outbox.append(self.tm.build(config.APID["HK_COMMS"],3,25,data_cm,now))
            self._duetime_comms += timedelta(seconds=config.HK_INTERVAL_S["HK_COMMS"])

        if now + timedelta(seconds=dt) >= self._duetime_adcs:
            data_adcs = struct.pack(">B B f f h h h f f f f ? ? f f f", config.HK_SID["HK_ADCS"], 
                                    self.sc.adcs.mode,
                                    self.sc.adcs.att_err,
                                    self.sc.adcs.rate,
                                    self.sc.adcs.rw1_spd,
                                    self.sc.adcs.rw2_spd,
                                    self.sc.adcs.rw3_spd,
                                    self.sc.adcs.mag_x,
                                    self.sc.adcs.mag_y,
                                    self.sc.adcs.mag_z,
                                    self.sc.adcs.sun_angle,
                                    self.sc.adcs.st_valid,
                                    self.sc.adcs.gnss_fix,
                                    self.sc.adcs.gnss_lat,
                                    self.sc.adcs.gnss_lon,
                                    self.sc.adcs.gnss_alt,
                                      )
            self._outbox.append(self.tm.build(config.APID["HK_ADCS"],3,25,data_adcs,now))
            self._duetime_adcs += timedelta(seconds=config.HK_INTERVAL_S["HK_ADCS"])



    def pop_tm(self) -> list[bytes]:
        """Hand over the queued TM packets to main.py and empty the queue."""
        out, self._outbox = self._outbox, []
        return out
