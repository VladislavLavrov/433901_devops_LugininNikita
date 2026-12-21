from collections import Counter, defaultdict
from ipaddress import ip_address
from pathlib import Path
from tempfile import TemporaryDirectory

from scapy.all import Ether, IP, IPv6, TCP, UDP, Raw, PcapReader, wrpcap


def summarize(packets, threshold=20):
    flows = {}
    seconds = Counter()
    protocols = Counter()
    interval = defaultdict(Counter)
    first = None
    for packet in packets:
        network = packet.getlayer(IP) or packet.getlayer(IPv6)
        if network is None:
            continue
        transport = packet.getlayer(TCP) or packet.getlayer(UDP)
        protocol = transport.name if transport is not None else str(
            network.proto if isinstance(network, IP) else network.nh)
        source = (str(ip_address(network.src)), int(transport.sport) if transport else 0)
        target = (str(ip_address(network.dst)), int(transport.dport) if transport else 0)
        left, right = sorted((source, target))
        key = (protocol, left, right)
        length = len(packet)
        moment = int(packet.time)
        if first is None:
            first = moment
        seconds[moment] += 1
        protocols[protocol] += 1
        interval[moment][source[0]] += 1
        stats = flows.setdefault(key, [0, 0])
        stats[0] += 1
        stats[1] += length
    if first is None:
        raise ValueError("Файл не содержит поддерживаемых IP-пакетов.")
    rows = [
        dict(protocol=p, source=a[0], sport=a[1], target=b[0], dport=b[1],
             packets=counts[0], bytes=counts[1])
        for (p, a, b), counts in flows.items()
    ]
    alerts = [
        dict(second=t-first, address=addr, packets=count)
        for t, sources in sorted(interval.items()) for addr, count in sorted(sources.items())
        if count > threshold
    ]
    graph = [dict(second=t-first, packets=count) for t, count in sorted(seconds.items())]
    return dict(packets=sum(seconds.values()), bytes=sum(r["bytes"] for r in rows),
                protocols=dict(protocols), flows=rows, alerts=alerts, graph=graph)


def read_capture(path):
    with PcapReader(str(path)) as packets:
        return summarize(packets)


def make_demo():
    packets = []
    for second, count in enumerate([4, 6, 5, 38, 7, 5, 4]):
        for i in range(count):
            ethernet = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
            if second == 3:
                frame = ethernet/IP(src="192.0.2.90", dst="192.0.2.20")/UDP(sport=52000, dport=9000)
            elif i % 2:
                frame = ethernet/IP(src="192.0.2.20", dst="192.0.2.10")/TCP(sport=443, dport=50100)
            else:
                frame = ethernet/IP(src="192.0.2.10", dst="192.0.2.20")/TCP(sport=50100, dport=443)
            frame = frame/Raw(b"synthetic demo")
            frame.time = 1700000000 + second + i / count
            packets.append(frame)
    with TemporaryDirectory() as directory:
        path = Path(directory) / "demo.pcap"
        wrpcap(str(path), packets)
        return read_capture(path)

