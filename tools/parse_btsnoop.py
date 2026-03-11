#!/usr/bin/env python3
"""Parse btsnoop HCI log and extract BLE ATT Write commands to handle 0x0017 (char 0xFF01).

btsnoop file format:
- 16-byte header: "btsnoop\0" + version(4) + datalink_type(4)
- Records: original_length(4) + included_length(4) + flags(4) + cumulative_drops(4) + timestamp(8) + data

HCI packet types (first byte in data for HCI UART):
- 0x01 = Command
- 0x02 = ACL Data
- 0x03 = Synchronous Data
- 0x04 = Event

For BLE ATT Write Request (opcode 0x12) and Write Command (opcode 0x52):
- ACL header: handle(2) + length(2)
- L2CAP header: length(2) + CID(2)  (CID=0x0004 for ATT)
- ATT: opcode(1) + handle(2) + value(...)
"""

import struct
import sys
from datetime import datetime, timedelta

BTSNOOP_EPOCH = datetime(2000, 1, 1)
BTSNOOP_MAGIC = b"btsnoop\x00"

def parse_btsnoop(filename):
    with open(filename, 'rb') as f:
        magic = f.read(8)
        if magic != BTSNOOP_MAGIC:
            print(f"Not a btsnoop file: {magic}")
            return []

        version, datalink_type = struct.unpack('>II', f.read(8))
        print(f"btsnoop version={version}, datalink_type={datalink_type}")
        # datalink_type: 1001=HCI UART, 1002=HCI BCSP, 2001=HCI Unencapsulated

        records = []
        rec_num = 0
        while True:
            hdr = f.read(24)
            if len(hdr) < 24:
                break
            rec_num += 1
            orig_len, incl_len, flags, drops, ts = struct.unpack('>IIIIq', hdr)

            data = f.read(incl_len)
            if len(data) < incl_len:
                break

            # Timestamp: microseconds since 2000-01-01
            ts_dt = BTSNOOP_EPOCH + timedelta(microseconds=ts)

            # flags: bit 0 = direction (0=sent, 1=received), bit 1 = command/event (for HCI)
            direction = "TX" if (flags & 1) == 0 else "RX"

            # For datalink_type 1001 (HCI UART), first byte is packet type indicator
            # For datalink_type 2001 (HCI Unencapsulated), the flags encode packet type
            if datalink_type in (1001, 1002):
                if len(data) < 1:
                    continue
                pkt_type = data[0]
                hci_data = data[1:]
            elif datalink_type == 2001:
                # Samsung uses this format
                # flags bits: 0=direction, 1=type (0=data, 1=cmd/evt)
                is_cmd_evt = (flags >> 1) & 1
                if direction == "TX":
                    pkt_type = 0x01 if is_cmd_evt else 0x02  # cmd or ACL
                else:
                    pkt_type = 0x04 if is_cmd_evt else 0x02  # event or ACL
                hci_data = data
            else:
                continue

            # We want ACL data (type 0x02)
            if pkt_type != 0x02:
                continue

            if len(hci_data) < 4:
                continue

            # ACL header
            handle_flags = struct.unpack('<H', hci_data[0:2])[0]
            acl_handle = handle_flags & 0x0FFF
            acl_len = struct.unpack('<H', hci_data[2:4])[0]

            if len(hci_data) < 4 + acl_len:
                continue

            acl_payload = hci_data[4:4+acl_len]

            if len(acl_payload) < 4:
                continue

            # L2CAP header
            l2cap_len = struct.unpack('<H', acl_payload[0:2])[0]
            l2cap_cid = struct.unpack('<H', acl_payload[2:4])[0]

            # CID 0x0004 = ATT
            if l2cap_cid != 0x0004:
                continue

            att_data = acl_payload[4:4+l2cap_len]
            if len(att_data) < 1:
                continue

            att_opcode = att_data[0]

            # ATT Write Request = 0x12, ATT Write Command = 0x52
            if att_opcode not in (0x12, 0x52):
                continue

            if len(att_data) < 3:
                continue

            att_handle = struct.unpack('<H', att_data[1:3])[0]
            att_value = att_data[3:]

            records.append({
                'rec_num': rec_num,
                'timestamp': ts_dt,
                'direction': direction,
                'acl_handle': acl_handle,
                'att_opcode': att_opcode,
                'att_handle': att_handle,
                'att_value': att_value,
            })

    return records

def main():
    files = sys.argv[1:] if len(sys.argv) > 1 else ['btsnoop_hci.log']

    all_records = []
    for fn in files:
        print(f"\n=== Parsing {fn} ===")
        records = parse_btsnoop(fn)
        all_records.extend(records)
        print(f"Found {len(records)} ATT Write records")

    # Filter for handle 0x0017 (our target write char FF01)
    target_handle = 0x0017
    target_records = [r for r in all_records if r['att_handle'] == target_handle and r['direction'] == 'TX']

    # Also check handle 0x0015 (CCCD for notifications)
    cccd_records = [r for r in all_records if r['att_handle'] == 0x0015 and r['direction'] == 'TX']

    # Also show all unique handles we wrote to
    all_handles = set()
    all_tx_records = [r for r in all_records if r['direction'] == 'TX']
    for r in all_tx_records:
        all_handles.add(r['att_handle'])

    print(f"\n=== All ATT handles written to (TX): {sorted([hex(h) for h in all_handles])} ===")
    print(f"Total TX ATT Write records: {len(all_tx_records)}")

    # Show all writes grouped by handle
    for handle in sorted(all_handles):
        handle_records = [r for r in all_tx_records if r['att_handle'] == handle]
        print(f"\n--- Handle 0x{handle:04x}: {len(handle_records)} writes ---")
        for r in handle_records[:5]:  # Show first 5
            hex_val = r['att_value'].hex()
            print(f"  [{r['timestamp'].strftime('%H:%M:%S.%f')}] opcode=0x{r['att_opcode']:02x} value={hex_val}")
        if len(handle_records) > 5:
            print(f"  ... and {len(handle_records)-5} more")

    print(f"\n=== Target handle 0x0017 (FF01 write char): {len(target_records)} writes ===")

    # Extract unique payloads and show timeline
    seen_payloads = {}
    for r in target_records:
        hex_val = r['att_value'].hex()
        ts_str = r['timestamp'].strftime('%H:%M:%S.%f')

        # Parse packet structure: [seq:2][80 00][len:2][0a][payload]
        raw = r['att_value']
        if len(raw) >= 7:
            seq = raw[0:2].hex()
            marker = raw[2:4].hex()
            pkt_len = struct.unpack('>H', raw[4:6])[0]
            sub_cmd = raw[6:7].hex()
            payload = raw[7:].hex() if len(raw) > 7 else ''

            # Get the command byte (first byte of payload after 0a prefix)
            cmd_prefix = ''
            if len(raw) > 7:
                cmd_prefix = raw[7:11].hex() if len(raw) > 10 else raw[7:].hex()

            print(f"[{ts_str}] seq={seq} marker={marker} len={pkt_len} sub={sub_cmd} cmd_prefix={cmd_prefix} full_payload={payload}")
        else:
            print(f"[{ts_str}] raw={hex_val}")

        if hex_val not in seen_payloads:
            seen_payloads[hex_val] = ts_str

    print(f"\n=== Unique payloads: {len(seen_payloads)} ===")
    for payload, first_ts in sorted(seen_payloads.items(), key=lambda x: x[1]):
        print(f"  [{first_ts}] {payload}")

if __name__ == '__main__':
    main()
