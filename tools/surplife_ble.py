#!/usr/bin/env python3
"""
SurpLife BLE Deck Lights Controller
Reverse-engineered protocol for YIQU Smart LED String Lights (B0FFSPTG67)
controlled via SurpLife app over Bluetooth Low Energy.

Protocol:
  - All commands write to GATT characteristic handle 0x0017
  - Notification handle 0x0015 must be enabled first (write 0x0100)
  - Packet format: [seq:2][8000][len:2][0a][payload]
  - Color uses HSB model (Hue 0-255, Saturation 0-100, Brightness 0-100)

Usage:
    python surplife_ble.py scan                     # Find nearby SurpLife devices
    python surplife_ble.py on                       # Turn on (white, full brightness)
    python surplife_ble.py off                      # Turn off
    python surplife_ble.py color RED                 # Set named color
    python surplife_ble.py color 0 100 100           # Set HSB (red, full sat, full bright)
    python surplife_ble.py brightness 50             # Set brightness (1-100)
    python surplife_ble.py --address XX:XX:XX:XX:XX:XX color BLUE

Device: E4:98:BB:31:B5:61 (discovered via HCI snoop 2026-03-07)
"""

import asyncio
import struct
import sys
from typing import Optional

from bleak import BleakClient, BleakScanner

# Default device address — override with --address
DEFAULT_ADDRESS = "E4:98:BB:31:B5:61"

# GATT UUIDs (from HCI snoop GATT discovery, 2026-03-07)
# Service 0xFFFF contains both characteristics:
#   0xFF02 (handle 0x0014) — READ|NOTIFY, descriptor at 0x0015
#   0xFF01 (handle 0x0017) — WRITE|WRITE_NR, command target
SERVICE_UUID = "0000ffff-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000ff02-0000-1000-8000-00805f9b34fb"   # Enable notifications
COMMAND_UUID = "0000ff01-0000-1000-8000-00805f9b34fb"   # Write commands here

# Legacy handle references (for direct handle access if UUID lookup fails)
NOTIFY_HANDLE = 0x0015
COMMAND_HANDLE = 0x0017

# Two zones on these lights
ZONE_1 = 0x24
ZONE_2 = 0x23

# Named colors (hue byte values, 0-255 mapped to 0-360°)
COLORS = {
    "red": 0x00,
    "orange": 0x15,
    "yellow": 0x2A,
    "green": 0x55,
    "cyan": 0x78,
    "blue": 0xAA,
    "purple": 0xD4,
    "pink": 0xE9,
    "white": None,  # special case — no hue
}


class SurpLifeLight:
    """BLE controller for SurpLife LED string lights."""

    def __init__(self, address: str = DEFAULT_ADDRESS):
        self.address = address
        self._seq = 0
        self._client: Optional[BleakClient] = None

    def _next_seq(self) -> int:
        self._seq += 1
        return self._seq

    def _build_packet(self, payload: bytes) -> bytes:
        """Build a SurpLife BLE command packet.

        Format: [seq_hi][seq_lo][0x80][0x00][0x00][len_hi][len_lo][0x0a][payload]
        """
        seq = self._next_seq()
        length = len(payload) + 2  # +2 for the length bytes themselves
        pkt = struct.pack(">HBB", seq, 0x80, 0x00)
        pkt += struct.pack(">H", length + 1)  # include 0x0a byte
        pkt += b"\x0a"
        pkt += payload
        return pkt

    def _color_payload(self, hue: int, saturation: int, brightness: int, zone: int = ZONE_1) -> bytes:
        """Build a set-color payload.

        Args:
            hue: 0-255 (maps to 0-360° color wheel)
            saturation: 0-100
            brightness: 0-100
            zone: ZONE_1 (0x24) or ZONE_2 (0x23)
        """
        return bytes([
            0xe0, 0x01, 0x00, 0xc1,
            hue & 0xFF,
            saturation & 0xFF,
            brightness & 0xFF,
            0x00, 0x00, 0x00, 0x00,
            0x14, 0x00, 0x00,
        ])

    def _off_payload(self, zone: int = ZONE_1) -> bytes:
        """Build a power-off payload."""
        return bytes([
            0xe0, 0x01, 0x00, zone,
            0x00, 0x00, 0x00, 0x00,
            0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        ])

    async def connect(self):
        """Connect to the BLE device and enable notifications."""
        self._client = BleakClient(self.address)
        await self._client.connect()
        print(f"Connected to {self.address}")

        # Enable notifications on characteristic 0xFF02 (handle 0x0015)
        try:
            await self._client.write_gatt_char(NOTIFY_UUID, b"\x01\x00", response=True)
        except Exception:
            # Fallback to raw handle if UUID lookup fails
            await self._client.write_gatt_char(NOTIFY_HANDLE, b"\x01\x00", response=True)
        print("Notifications enabled")

    async def disconnect(self):
        """Disconnect from the BLE device."""
        if self._client and self._client.is_connected:
            await self._client.disconnect()
            print("Disconnected")

    async def _send(self, payload: bytes):
        """Build and send a command packet."""
        pkt = self._build_packet(payload)
        try:
            await self._client.write_gatt_char(COMMAND_UUID, pkt, response=False)
        except Exception:
            await self._client.write_gatt_char(COMMAND_HANDLE, pkt, response=False)

    async def set_color(self, hue: int, saturation: int = 100, brightness: int = 100):
        """Set light color using HSB values.

        Args:
            hue: 0-255 (0=red, 85=green, 170=blue)
            saturation: 0-100
            brightness: 1-100
        """
        # Send to both zones
        await self._send(self._color_payload(hue, saturation, brightness, ZONE_1))
        await asyncio.sleep(0.05)
        await self._send(self._color_payload(hue, saturation, brightness, ZONE_2))
        print(f"Color set: hue={hue} sat={saturation}% bri={brightness}%")

    async def set_named_color(self, name: str, brightness: int = 100):
        """Set a named color."""
        name = name.lower()
        if name not in COLORS:
            print(f"Unknown color: {name}. Available: {', '.join(COLORS.keys())}")
            return
        hue = COLORS[name]
        if hue is None:
            # White = low saturation
            await self.set_color(0, 0, brightness)
        else:
            await self.set_color(hue, 100, brightness)

    async def set_brightness(self, brightness: int):
        """Set brightness (1-100) while keeping current color.

        Since we don't know the current color, defaults to white.
        """
        await self.set_color(0, 0, max(1, min(100, brightness)))

    async def turn_off(self):
        """Turn lights off."""
        await self._send(self._off_payload(ZONE_1))
        await asyncio.sleep(0.05)
        await self._send(self._off_payload(ZONE_2))
        print("Lights OFF")

    async def turn_on(self, brightness: int = 100):
        """Turn lights on (white, specified brightness)."""
        await self.set_color(0, 0, brightness)
        print("Lights ON")


async def scan_devices():
    """Scan for nearby BLE devices that might be SurpLife lights."""
    print("Scanning for BLE devices (10 seconds)...")
    devices = await BleakScanner.discover(timeout=10.0, return_adv=True)
    sorted_devs = sorted(devices.values(), key=lambda x: x[1].rssi, reverse=True)
    for dev, adv in sorted_devs:
        name = dev.name or adv.local_name or "(unknown)"
        print(f"  {dev.address}  RSSI:{adv.rssi:4d}  {name}")
    print(f"\nTotal: {len(devices)} devices found")
    print(f"Your deck lights are likely: {DEFAULT_ADDRESS}")


async def main():
    args = sys.argv[1:]

    if not args:
        print(__doc__)
        return

    # Parse --address flag
    address = DEFAULT_ADDRESS
    if "--address" in args:
        idx = args.index("--address")
        address = args[idx + 1]
        args = args[:idx] + args[idx + 2:]

    cmd = args[0].lower()

    if cmd == "scan":
        await scan_devices()
        return

    light = SurpLifeLight(address)
    try:
        await light.connect()

        if cmd == "on":
            bri = int(args[1]) if len(args) > 1 else 100
            await light.turn_on(bri)
        elif cmd == "off":
            await light.turn_off()
        elif cmd == "color":
            if len(args) >= 4:
                # HSB values
                await light.set_color(int(args[1]), int(args[2]), int(args[3]))
            elif len(args) >= 2:
                # Named color
                bri = int(args[2]) if len(args) > 2 else 100
                await light.set_named_color(args[1], bri)
            else:
                print("Usage: color <name> or color <hue> <sat> <bri>")
        elif cmd == "brightness":
            if len(args) >= 2:
                await light.set_brightness(int(args[1]))
            else:
                print("Usage: brightness <1-100>")
        else:
            print(f"Unknown command: {cmd}")
            print("Commands: scan, on, off, color, brightness")

    finally:
        await light.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
