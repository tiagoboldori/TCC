from src.ApplicationSpecific.DSA.DSA_Interface import DSA_Interface
from src.ApplicationSpecific.Packet import Packet


class HashNode:
    def __init__(self, packet_id: int, packet: Packet):
        self.__id = packet_id
        self.__packet = packet
        self.next = None

    def get_id(self) -> int:
        return self.__id

    def set_id(self, packet_id: int):
        self.__id = packet_id

    def get_packet(self) -> Packet:
        return self.__packet

    def set_packet(self, packet: Packet):
        self.__packet = packet


class HashTable(DSA_Interface):
    def __init__(self, capacity: int = 257):
        self.__capacity = capacity
        self.__buckets: list[HashNode | None] = [None] * self.__capacity
        self.__size = 0

    def _hash(self, packet_id) -> int:
        return hash(packet_id) % self.__capacity

    def get_packet(self, packet_id) -> dict:
        time = 1  # Custo base: cálculo do hash e acesso direto ao bucket

        index = self._hash(packet_id)
        time+=1

        current = self.__buckets[index]
        time+=1

        while current is not None:
            time += 1  # Contabiliza cada comparação/nó percorrido na cadeia de colisão
            if current.get_id() == packet_id:
                return {"packet": current.get_packet(), "time": time}
            current = current.next
            time += 1

        return {"packet": None, "time": time}

    def add_packet(self, packet_id, packet):
        # Insere no bucket correspondente; se o ID já existe, apenas atualiza o pacote
        # (mesmo comportamento idempotente da LinkedList e da SkipList)
        index = self._hash(packet_id)
        current = self.__buckets[index]

        if current is None:
            self.__buckets[index] = HashNode(packet_id, packet)
            self.__size += 1
            return

        while True:
            if current.get_id() == packet_id:
                current.set_packet(packet)
                return
            if current.next is None:
                break
            current = current.next

        current.next = HashNode(packet_id, packet)
        self.__size += 1

    def remove_packet(self, packet_id) -> bool:
        # O tamanho só diminui se o pacote foi efetivamente localizado e removido
        index = self._hash(packet_id)
        current = self.__buckets[index]
        prev = None

        while current is not None:
            if current.get_id() == packet_id:
                if prev is None:
                    self.__buckets[index] = current.next
                else:
                    prev.next = current.next
                self.__size -= 1
                return True
            prev = current
            current = current.next

        return False

    def get_all_packets(self) -> list:
        packets = []
        for bucket in self.__buckets:
            current = bucket
            while current is not None:
                if current.get_packet() is not None:
                    packets.append(current.get_packet().get_data())
                current = current.next
        return packets

    def get_size(self) -> int:
        return self.__size