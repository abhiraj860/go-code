# Adapter
from abc import ABC, abstractmethod

class Target(ABC):
    @abstractmethod
    def request(self):...
    
class OldService:
    def old_service(self):
        print("old service called") 
        
class Adapter(Target):
    def __init__(self, service):
        self.service = service

    def request(self):
        self.service.old_service()
        
Adapter(OldService()).request()
        