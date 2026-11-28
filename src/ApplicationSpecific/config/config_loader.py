
from src.ApplicationSpecific.DSA.SkipList import SkipList
from src.ApplicationSpecific.DSA.BinaryTree import BinaryTree
from src.ApplicationSpecific.DSA.LinkedList import LinkedList
from src.ApplicationSpecific.DSA.HashTable import HashTable

DSAs = {
    "LinkedList": LinkedList,
    "SkipList": SkipList,
    "HashTable": HashTable,
}



#def ClientFactory(name: str, data_structure: str):
#    if data_structure in DSAs:
#        return Client(name, data_structure)
#    else:
#        raise ValueError(f"Invalid data structure: {data_structure}")