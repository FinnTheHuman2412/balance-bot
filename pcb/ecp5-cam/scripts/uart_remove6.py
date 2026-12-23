"""D-6L-14: remove the FTDI UART from the board (FT2232H channel B is not available in 245 sync FIFO mode, AN_130).

usage: python3 scripts/uart_remove6.py src.kicad_pcb dst.kicad_pcb

- deletes TP18 / TP19 (UART test points) and every track / via of FTDI_TXD / RXD / RTS_N / CTS_N
  (the A13-B14 fan-out fingers);
- gives U5 A13 / A14 / B13 / B14 and U7 pins 38-41 (BDBUS0-3) the schematic's unconnected-(...) nets, so parity
  stays 0.
"""
import sys

import pcbnew

src, dst = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src)
NC = {('U7', '38'): 'unconnected-(U7-BDBUS0-Pad38)', ('U7', '39'): 'unconnected-(U7-BDBUS1-Pad39)',
      ('U7', '40'): 'unconnected-(U7-BDBUS2-Pad40)', ('U7', '41'): 'unconnected-(U7-BDBUS3-Pad41)',
      ('U5', 'A13'): 'unconnected-(U5D-PT65A-PadA13)', ('U5', 'A14'): 'unconnected-(U5D-PT65B-PadA14)',
      ('U5', 'B13'): 'unconnected-(U5D-PT60A-PadB13)', ('U5', 'B14'): 'unconnected-(U5D-PT67A-PadB14)'}
UART = {'FTDI_TXD', 'FTDI_RXD', 'FTDI_RTS_N', 'FTDI_CTS_N'}
trash = []                                   # keep the removed wrappers alive (SWIG)
for t in list(b.GetTracks()):
    if t.GetNetname() in UART:
        trash.append(t)
        b.Remove(t)
for ref in ('TP18', 'TP19'):
    f = b.FindFootprintByReference(ref)
    trash.append(f)
    b.Remove(f)
for f in b.GetFootprints():
    for p in f.Pads():
        k = (f.GetReference(), p.GetNumber())
        if k in NC:
            ni = b.FindNet(NC[k])
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, NC[k])
                b.Add(ni)
            p.SetNet(ni)
print(f'removed {len(trash) - 2} UART tracks / vias and TP18 / TP19; re-netted {len(NC)} pads')
b.Save(dst)
