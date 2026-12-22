"""Bench tool for Feetech SCS servos (no ROS needed).

    ros2 run eyes_driver scs_tool --port /dev/eye_servos scan
    ros2 run eyes_driver scs_tool --port /dev/eye_servos set-id 1 3     # ONE servo on the bus only
    ros2 run eyes_driver scs_tool --port /dev/eye_servos read 3
    ros2 run eyes_driver scs_tool --port /dev/eye_servos center 3       # move to 511 (horn fitting)

Register map: docs/hardware/SERVO_DECISION.md (Feetech scscl.py). SCS series is big-endian.
"""
import argparse
import sys
import time

from eyes_driver.scs_protocol import (ADDR_GOAL_POSITION, ADDR_PRESENT_POSITION,
                                      ADDR_TORQUE_ENABLE, ScsBus)

ADDR_ID = 5
ADDR_LOCK = 48
CENTER = 511


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/eye_servos')
    ap.add_argument('--baud', type=int, default=1_000_000)
    ap.add_argument('--little-endian', action='store_true', help='STS series; SCS0009 is big-endian')
    ap.add_argument('--echo', action='store_true', help='adapter echoes TX bytes')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('scan')
    p = sub.add_parser('set-id'); p.add_argument('old', type=int); p.add_argument('new', type=int)
    p = sub.add_parser('read'); p.add_argument('id', type=int)
    p = sub.add_parser('center'); p.add_argument('id', type=int)
    a = ap.parse_args(argv)

    bus = ScsBus(a.port, a.baud, big_endian=not a.little_endian, echo=a.echo)
    try:
        if a.cmd == 'scan':
            found = [i for i in range(0, 254) if bus.ping(i)]
            print('found IDs:', found or 'none')
            return 0 if found else 1
        if a.cmd == 'set-id':
            if not 0 <= a.new <= 253:
                sys.exit('new ID must be 0..253')
            if not bus.ping(a.old):
                sys.exit(f'no servo answers at ID {a.old}')
            bus.write_byte(a.old, ADDR_LOCK, 0)      # unlock EPROM
            bus.write_byte(a.old, ADDR_ID, a.new)
            time.sleep(0.05)
            bus.write_byte(a.new, ADDR_LOCK, 1)      # lock EPROM
            ok = bus.ping(a.new)
            print(f'ID {a.old} -> {a.new}:', 'OK' if ok else 'FAILED (no answer at new ID)')
            return 0 if ok else 1
        if a.cmd == 'read':
            pos = bus.read_word(a.id, ADDR_PRESENT_POSITION)
            print(f'ID {a.id} present position:', pos)
            return 0 if pos is not None else 1
        if a.cmd == 'center':
            bus.write_byte(a.id, ADDR_TORQUE_ENABLE, 1)
            bus.write_word(a.id, ADDR_GOAL_POSITION, CENTER)
            time.sleep(0.5)
            print(f'ID {a.id} at', bus.read_word(a.id, ADDR_PRESENT_POSITION), f'(target {CENTER})')
            return 0
    finally:
        bus.close()


if __name__ == '__main__':
    sys.exit(main())
