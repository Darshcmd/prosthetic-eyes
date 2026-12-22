import math

import pytest

from eyes_driver import scs_protocol as scs
from eyes_driver.servo_model import CENTER, JointCal, MockBus


def test_ping_packet_checksum():
    # ID 1, LEN 2, PING: ~(1+2+1) & 0xFF = 0xFB
    assert scs.ping_packet(1) == bytes([0xFF, 0xFF, 0x01, 0x02, 0x01, 0xFB])


def test_read_packet():
    pkt = scs.read_packet(1, scs.ADDR_PRESENT_POSITION, 2)
    assert pkt == bytes([0xFF, 0xFF, 0x01, 0x04, 0x02, 0x38, 0x02, (~(1 + 4 + 2 + 0x38 + 2)) & 0xFF])


def test_write_goal_big_and_little_endian():
    big = scs.write_packet(2, scs.ADDR_GOAL_POSITION, scs.encode_word(0x01FF, True))
    little = scs.write_packet(2, scs.ADDR_GOAL_POSITION, scs.encode_word(0x01FF, False))
    assert big[5:8] == bytes([0x2A, 0x01, 0xFF])
    assert little[5:8] == bytes([0x2A, 0xFF, 0x01])
    assert big[3] == 5  # LEN = 3 params + 2


def test_sync_write_layout():
    pkt = scs.sync_write_packet(scs.ADDR_GOAL_POSITION, {1: b'\x01\xff', 2: b'\x02\x00'})
    assert pkt[2] == 0xFE and pkt[4] == scs.SYNC_WRITE
    assert pkt[3] == (2 + 1) * 2 + 4  # (L+1)*N + 4
    assert pkt[5:-1] == bytes([0x2A, 2, 1, 0x01, 0xFF, 2, 0x02, 0x00])
    assert pkt[-1] == scs.checksum(pkt[2:-1])
    with pytest.raises(ValueError):
        scs.sync_write_packet(0x2A, {1: b'\x01', 2: b'\x01\x02'})


def test_parse_status_roundtrip_and_junk():
    body = bytes([3, 4, 0, 0x01, 0xFF])  # id 3, len 4, error 0, two params
    pkt = b'\x00\x13' + b'\xff\xff' + body + bytes([scs.checksum(body)])
    sid, err, params, used = scs.parse_status(pkt)
    assert (sid, err, params, used) == (3, 0, b'\x01\xff', len(pkt))
    assert scs.decode_word(params, True) == 511
    assert scs.parse_status(pkt[:-2]) is None
    bad = pkt[:-1] + bytes([pkt[-1] ^ 1])
    with pytest.raises(ValueError):
        scs.parse_status(bad)


def test_calibration_roundtrip_and_limits():
    cal = JointCal(1, offset=7, direction=-1, lower=-0.5, upper=0.5)
    assert cal.to_ticks(0.0) == CENTER + 7
    t = cal.to_ticks(0.3)
    assert abs(cal.to_angle(t) - 0.3) < math.radians(0.3)
    assert cal.to_angle(cal.to_ticks(2.0)) == pytest.approx(0.5, abs=0.005)


def test_mock_servo_rate_limit():
    bus = MockBus([1], tau=0.001, sec_per_60deg=0.1)
    cal = JointCal(1, lower=-1.2, upper=1.2)
    bus.sync_write_goals({1: cal.to_ticks(math.radians(60))})
    for _ in range(5):  # 0.05 s -> at most 30 deg
        bus.step(0.01)
    a = cal.to_angle(bus.read_positions()[1])
    assert math.radians(28) < a < math.radians(32)
    for _ in range(20):
        bus.step(0.01)
    assert cal.to_angle(bus.read_positions()[1]) == pytest.approx(math.radians(60), abs=0.01)


def test_scs_tool_set_id_unlocks_writes_locks(monkeypatch):
    from eyes_driver import scs_tool

    calls = []

    class FakeBus:
        def __init__(self, *a, **k):
            self.ids = {1}

        def ping(self, sid):
            return sid in self.ids

        def write_byte(self, sid, addr, value):
            calls.append((sid, addr, value))
            if addr == scs_tool.ADDR_ID:
                self.ids = {value}

        def close(self):
            pass

    monkeypatch.setattr(scs_tool, 'ScsBus', FakeBus)
    assert scs_tool.main(['--port', 'x', 'set-id', '1', '3']) == 0
    assert calls == [(1, 48, 0), (1, 5, 3), (3, 48, 1)]


def test_bus_survives_corrupt_and_missing_replies():
    """Regression (review t3): checksum error raised through the driver; silent servo stalled it."""
    import time as _t
    from eyes_driver import scs_protocol as scs

    class FakeSerial:
        timeout = 0.005
        in_waiting = 0

        def __init__(self, reply):
            self.reply = reply

        def reset_input_buffer(self):
            pass

        def write(self, pkt):
            pass

        def read(self, n):
            r, self.reply = self.reply, b''
            return r

    bus = scs.ScsBus.__new__(scs.ScsBus)
    bus.big_endian, bus.echo, bus.errors = True, False, 0
    bus.ser = FakeSerial(bytes([0xFF, 0xFF, 1, 4, 0, 2, 0, 0x00]))  # bad checksum
    assert bus.read_word(1, scs.ADDR_PRESENT_POSITION) is None
    bus.ser = FakeSerial(b'')
    t0 = _t.monotonic()
    assert bus.read_word(1, scs.ADDR_PRESENT_POSITION) is None
    assert _t.monotonic() - t0 < 0.02
    assert bus.errors == 2
