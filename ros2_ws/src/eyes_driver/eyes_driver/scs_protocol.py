"""Feetech SCS/STS serial bus servo protocol (pure Python, pyserial for I/O).

Instruction packet: 0xFF 0xFF ID LEN INSTR PARAM... CHECKSUM
Status packet:      0xFF 0xFF ID LEN ERROR PARAM... CHECKSUM
LEN = number of params + 2. CHECKSUM = ~(ID + LEN + INSTR/ERROR + sum(params)) & 0xFF.

Endianness of 2-byte registers: SCS series (SCS0009, SCS15) is BIG-endian,
STS/SMS series is little-endian. UNVERIFIED on hardware: confirm by reading
present position at a known angle before trusting it.
"""
import time

HEADER = b'\xff\xff'
BROADCAST_ID = 0xFE

PING = 0x01
READ = 0x02
WRITE = 0x03
SYNC_WRITE = 0x83

# SCS0009 control table (memory addresses)
ADDR_TORQUE_ENABLE = 0x28    # 1 byte
ADDR_GOAL_POSITION = 0x2A    # 2 bytes
ADDR_GOAL_TIME = 0x2C        # 2 bytes
ADDR_GOAL_SPEED = 0x2E       # 2 bytes
ADDR_PRESENT_POSITION = 0x38  # 2 bytes


def checksum(body):
    return (~sum(body)) & 0xFF


def encode_word(value, big_endian=True):
    value = int(value) & 0xFFFF
    hi, lo = value >> 8, value & 0xFF
    return bytes([hi, lo]) if big_endian else bytes([lo, hi])


def decode_word(data, big_endian=True):
    a, b = data[0], data[1]
    return (a << 8 | b) if big_endian else (b << 8 | a)


def make_packet(servo_id, instr, params=b''):
    params = bytes(params)
    body = bytes([servo_id, len(params) + 2, instr]) + params
    return HEADER + body + bytes([checksum(body)])


def ping_packet(servo_id):
    return make_packet(servo_id, PING)


def read_packet(servo_id, addr, length):
    return make_packet(servo_id, READ, [addr, length])


def write_packet(servo_id, addr, data):
    return make_packet(servo_id, WRITE, bytes([addr]) + bytes(data))


def sync_write_packet(addr, data_by_id):
    """data_by_id: {id: bytes}, all of equal length."""
    lens = {len(d) for d in data_by_id.values()}
    if len(lens) != 1:
        raise ValueError('sync write needs equal data lengths')
    n = lens.pop()
    params = bytes([addr, n])
    for sid, d in data_by_id.items():
        params += bytes([sid]) + bytes(d)
    return make_packet(BROADCAST_ID, SYNC_WRITE, params)


def parse_status(buf):
    """Parse one status packet from the start of `buf` (after skipping junk).

    Returns (id, error, params, bytes_consumed) or None if incomplete.
    Raises ValueError on checksum mismatch.
    """
    start = bytes(buf).find(HEADER)
    if start < 0 or len(buf) < start + 4:
        return None
    sid, length = buf[start + 2], buf[start + 3]
    end = start + 4 + length
    if len(buf) < end:
        return None
    body = bytes(buf[start + 2:end - 1])
    if checksum(body) != buf[end - 1]:
        raise ValueError('status checksum mismatch')
    return sid, buf[start + 4], bytes(buf[start + 5:end - 1]), end


class ScsBus:
    """Half-duplex bus over a USB-TTL adapter. The adapter echoes nothing
    (URT-1 / Waveshare adapter handle direction); if yours echoes TX, set echo=True."""

    def __init__(self, port, baud=1_000_000, timeout=0.005, big_endian=True, echo=False):
        """timeout: max wait for one status reply (s). 1 Mbps reply + USB latency is ~1-2 ms;
        keep it small so a silent servo cannot stall the control loop."""
        import serial  # pyserial; imported here so the protocol module has no hard dep
        self.ser = serial.Serial(port, baud, timeout=timeout)
        self.big_endian = big_endian
        self.echo = echo
        self.errors = 0  # corrupted or missing replies, for diagnostics

    def _txrx(self, packet, expect_reply=True):
        self.ser.reset_input_buffer()
        self.ser.write(packet)
        if self.echo:
            self.ser.read(len(packet))
        if not expect_reply:
            return None
        buf = b''
        deadline = time.monotonic() + self.ser.timeout
        while time.monotonic() < deadline:
            buf += self.ser.read(max(1, self.ser.in_waiting))
            try:
                res = parse_status(buf)
            except ValueError:  # corrupted byte on the bus: drop this reply, never crash
                self.errors += 1
                return None
            if res:
                return res
        self.errors += 1
        return None

    def ping(self, sid):
        return self._txrx(ping_packet(sid)) is not None

    def write_byte(self, sid, addr, value):
        return self._txrx(write_packet(sid, addr, [value]))

    def write_word(self, sid, addr, value):
        return self._txrx(write_packet(sid, addr, encode_word(value, self.big_endian)))

    def read_word(self, sid, addr):
        res = self._txrx(read_packet(sid, addr, 2))
        if res is None or len(res[2]) < 2:
            return None
        return decode_word(res[2], self.big_endian)

    def sync_write_words(self, addr, values_by_id):
        pkt = sync_write_packet(addr, {i: encode_word(v, self.big_endian)
                                       for i, v in values_by_id.items()})
        self._txrx(pkt, expect_reply=False)

    def close(self):
        self.ser.close()
