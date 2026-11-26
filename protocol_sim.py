#!/usr/bin/env python3
"""
Soru 3 + Soru 5: UDP uzerinde guvenilir ve sirali veri aktarimi protokolu
ve calisan bir simulasyonu.

TASARIM (Soru 3)
----------------
UDP'yi katman olarak kullanip uzerindeki ozel protokol su ozellikleri saglar:

1. Siralama: Her veri paketinde artan bir sira numarasi (seq_no) bulunur.
2. Onaylama (ACK): Alici her gelen veri paketine bir ACK gonderir.
3. Selektif tekrar: Gonderen pencere icinde paketler gonderir ve her paket icin
   ayr bir zamanlayici tutar. Zaman asiminda Sadece onaylanmamis o paket
   yeniden gonderilir (GBN'deki gibi tum pencere degil).
4. Tekrar tespiti: Alici zaten teslim ettigi (seq < expected) veya zaten
   tamponunda bekleyen bir paketi tekrar alir ise onu iki kez teslim etmez;
   sadece ACK'i yeniden gonderir.
5. Sirasi bozulma karsiligi: Alici, expected_seq'den buyuk geleni tamponlar;
   expected_seq'e ulasildigi zaman tampondaki ardisfik paketleri sirayla teslim eder.
6. Akis denetimi: Sabit boyutlu gonderme penceresi (WINDOW_SIZE).

Kanal modeli (UDP esdegeri): paket kaybi (%20), paket cogaltma (tekrar)
ve sirari bozma (bazı paketlerin ertelenmesi). ACK'lar da aynı kanaldan gecer
dolayi kaybolabilir/gecikebilir (bu da zaman asimini tetikler).

DISCRETE-EVENT SIMULASYON
-------------------------
heapq uzerinden zaman tabanli olay kuyrugu. Zaman birimi = "tik".
"""

import heapq
import random
import sys
import time

NUM_MESSAGES = 10000
WINDOW_SIZE = 50
RTO = 20
CHANNEL_DELAY = 2
LOSS_RATE = 0.20
DUP_RATE = 0.10
REORDER_RATE = 0.10
REORDER_EXTRA_DELAY = 8

random.seed(42)

class Channel:
    """Kaybi, cogalti ve sirari bozma simule eden iki yonlu kanal."""

    def __init__(self, event_q, counter, rng):
        self.eq = event_q
        self.counter = counter
        self.rng = rng
        self.stats = {"data_tx": 0, "ack_tx": 0,
                      "data_loss": 0, "ack_loss": 0,
                      "data_dup": 0, "reorder": 0}

    def _push(self, delay, kind, payload, t):
        c = next(self.counter)
        heapq.heappush(self.eq, (t + delay, c, kind, payload))

    def send_data(self, seq, t):
        """Gonderen -> Alici yonunde veri paketi."""
        self.stats["data_tx"] += 1
        if self.rng.random() < LOSS_RATE:
            self.stats["data_loss"] += 1
            return  # paket kayboldu
        if self.rng.random() < DUP_RATE:
            self.stats["data_dup"] += 1
            self._push(1, "arrive_rx", seq, t)
        if self.rng.random() < REORDER_RATE:
            self.stats["reorder"] += 1
            self._push(REORDER_EXTRA_DELAY, "arrive_rx", seq, t)
        else:
            self._push(CHANNEL_DELAY, "arrive_rx", seq, t)

    def send_ack(self, ack_no, t):
        """Alici -> Gonderen yonunde ACK."""
        self.stats["ack_tx"] += 1
        if self.rng.random() < LOSS_RATE:
            self.stats["ack_loss"] += 1
            return
        if self.rng.random() < REORDER_RATE:
            self.stats["reorder"] += 1
            self._push(REORDER_EXTRA_DELAY, "arrive_ack", ack_no, t)
        else:
            self._push(CHANNEL_DELAY, "arrive_ack", ack_no, t)


class Receiver:
    """Guvenli, sirali teslim yapan alici."""

    def __init__(self, channel, rng):
        self.channel = channel
        self.rng = rng
        self.expected = 0
        self.buffer = {}
        self.delivered = []
        self.dup_count = 0
        self.out_of_order_arrivals = 0
        self.arrival_count = 0

    def on_data(self, seq, t):
        self.arrival_count += 1
        if seq < self.expected:
            self.dup_count += 1
            self.channel.send_ack(seq, t)
            return
        if seq in self.buffer:
            self.dup_count += 1
            self.channel.send_ack(seq, t)
            return
        if seq > self.expected:
            self.out_of_order_arrivals += 1
            self.buffer[seq] = f"msg-{seq}"
            self.channel.send_ack(seq, t)
            return
        self.delivered.append(f"msg-{seq}")
        self.expected += 1
        while self.expected in self.buffer:
            self.delivered.append(self.buffer.pop(self.expected))
            self.expected += 1
        self.channel.send_ack(seq, t)


class Sender:
    """Pencere ve zamanlayici kullanan guvenilir gonderici."""

    def __init__(self, channel, rng, n_messages):
        self.channel = channel
        self.rng = rng
        self.n_messages = n_messages
        self.next_seq = 0
        self.base = 0
        self.unacked = {}
        self.acked = set()
        self.retransmissions = 0

    def try_send(self, t):
        while self.next_seq < self.base + WINDOW_SIZE and self.next_seq < self.n_messages:
            seq = self.next_seq
            self.unacked[seq] = t
            self.channel.send_data(seq, t)
            c = next(self.channel.counter)
            heapq.heappush(self.channel.eq, (t + RTO, c, "timeout", seq))
            self.next_seq += 1

    def on_ack(self, ack_no, t):
        if ack_no in self.unacked and ack_no not in self.acked:
            self.acked.add(ack_no)
            while self.base in self.acked:
                self.acked.discard(self.base)
                self.unacked.pop(self.base, None)
                self.base += 1
            self.try_send(t)

    def on_timeout(self, seq, t):
        if seq in self.unacked and seq not in self.acked:
            self.retransmissions += 1
            self.channel.send_data(seq, t)
            c = next(self.channel.counter)
            heapq.heappush(self.channel.eq, (t + RTO, c, "timeout", seq))


def run_simulation():
    event_q = []
    counter = iter(range(1 << 62))
    rng = random.Random(42)
    channel = Channel(event_q, counter, rng)
    receiver = Receiver(channel, rng)
    sender = Sender(channel, rng, NUM_MESSAGES)
    sender.try_send(0)

    last_t = 0
    while event_q:
        t, _, kind, payload = heapq.heappop(event_q)
        last_t = t
        if kind == "send":
            sender.try_send(t)
        elif kind == "arrive_rx":
            receiver.on_data(payload, t)
        elif kind == "arrive_ack":
            sender.on_ack(payload, t)
        elif kind == "timeout":
            sender.on_timeout(payload, t)
        if sender.base >= NUM_MESSAGES and not sender.unacked:
            break

    return sender, receiver, channel, last_t


def main():
    t0 = time.perf_counter()
    sender, receiver, channel, last_t = run_simulation()
    wall = time.perf_counter() - t0

    delivered = receiver.delivered
    ok = (len(delivered) == NUM_MESSAGES and
          delivered == [f"msg-{i}" for i in range(NUM_MESSAGES)])

    print("=== UDP Uzerinde Guvenli-Sirali Protokol Simulasyonu ===")
    print(f"Hedef mesaj sayisi : {NUM_MESSAGES}")
    print(f"Pencere boyutu     : {WINDOW_SIZE}")
    print(f"Zaman asimi (RTO)  : {RTO} tik")
    print(f"Kanal kaybi        : %{LOSS_RATE*100:.0f}")
    print(f"Paket cogaltma     : %{DUP_RATE*100:.0f}")
    print(f"Sirasi bozulma     : %{REORDER_RATE*100:.0f}")
    print()
    print("--- Sonuclar ---")
    print(f"Toplam veri iletimi (yeniden gonderimler dahil): {channel.stats['data_tx']}")
    print(f"Yeniden gonderim sayisi                       : {sender.retransmissions}")
    print(f"Aliciya gelen veri paketi (tekrarlar dahil)   : {receiver.arrival_count}")
    print(f"Tespit edilen tekrar paketi                   : {receiver.dup_count}")
    print(f"Sirasi bozuk gelen paket                      : {receiver.out_of_order_arrivals}")
    print(f"ACK iletimi                                   : {channel.stats['ack_tx']}")
    print(f"Kayip veri paketi                             : {channel.stats['data_loss']}")
    print(f"Kayip ACK                                     : {channel.stats['ack_loss']}")
    print(f"Teslim edilen mesaj                           : {len(delivered)}")
    print(f"Sirali dogrulama (msg-0 .. msg-{NUM_MESSAGES-1}): {'BASARILI' if ok else 'BASARISIZ'}")
    print(f"Simulasyon sonu zamani (tik)                  : {last_t}")
    print(f"Calisma suresi (gercek saniye)                : {wall:.4f}")
    print()
    if ok:
        print("SONUC: Tum mesajlar tekrarsiz ve dogru sirada teslim edildi.")
    else:
        print("SONUC: DOGRULAMA BASARISIZ!")
        sys.exit(1)


if __name__ == "__main__":
    main()
