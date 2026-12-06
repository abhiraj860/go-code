# Observer pattern
from abc import ABC, abstractmethod

class Observer(ABC):
    @abstractmethod
    def update(self):...   
    
class EmailObserver(Observer):
    def update(self, event):
        print("Email received,", event) 
        
class SMSObserver(Observer):
    def update(self, event):
        print("SMS received", event)
        
class Subject:
    def __init__(self):
        self.observers = []
        
    def subscribe(self, obs):
        self.observers.append(obs)
        
    def unsubscribe(self, obs):
        self.observers.remove(obs)
        
    def notify(self, event):
        for obs in self.observers:
            obs.update(event)
            
            
a = Subject()
a.subscribe(EmailObserver())
a.subscribe(SMSObserver())
a.notify("aditya")