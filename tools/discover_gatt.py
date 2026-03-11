#!/usr/bin/env python3
"""Discover GATT services/characteristics for SurpLife deck lights.

Run from Windows (needs Bluetooth access):
    python discover_gatt.py [MAC_ADDRESS]

This maps ATT handle numbers (from HCI snoop) to proper UUIDs
that ESPHome's ble_client component needs.
"""

import asyncio
import sys

from bleak import BleakClient, BleakScanner

DEFAULT_ADDRESS = "E4:98:BB:31:B5:61"


async def discover(address: str):
    print(f"Connecting to {address}...")
    async with BleakClient(address) as client:
        print(f"Connected: {client.is_connected}")
        print(f"\n{'='*60}")
        print(f"GATT Service Tree for {address}")
        print(f"{'='*60}\n")

        for service in client.services:
            print(f"Service: {service.uuid}")
            print(f"  Description: {service.description}")
            print(f"  Handle: 0x{service.handle:04X}")

            for char in service.characteristics:
                props = ", ".join(char.properties)
                print(f"\n  Characteristic: {char.uuid}")
                print(f"    Handle: 0x{char.handle:04X}")
                print(f"    Properties: {props}")
                print(f"    Description: {char.description}")

                for desc in char.descriptors:
                    print(f"    Descriptor: {desc.uuid} (handle 0x{desc.handle:04X})")
                    try:
                        val = await client.read_gatt_descriptor(desc.handle)
                        print(f"      Value: {val.hex()}")
                    except Exception as e:
                        print(f"      Read error: {e}")

            print()


async def main():
    address = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ADDRESS

    # First check if device is in range
    print(f"Scanning for {address}...")
    device = await BleakScanner.find_device_by_address(address, timeout=10.0)
    if not device:
        print(f"Device {address} not found. Is it powered on and in range?")
        print("\nNearby devices:")
        devices = await BleakScanner.discover(timeout=5.0, return_adv=True)
        for dev, adv in sorted(devices.values(), key=lambda x: x[1].rssi, reverse=True)[:10]:
            name = dev.name or adv.local_name or "(unknown)"
            print(f"  {dev.address}  RSSI:{adv.rssi:4d}  {name}")
        return

    await discover(address)


if __name__ == "__main__":
    asyncio.run(main())
