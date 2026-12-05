import threading

class Singleton:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialised = False
        return cls._instance
    
    def __init__(self):
        if self._initialised:
            return 
        self._initialised = True
        self.booking = {}
        
s1 = Singleton()
s1.booking["b1"] = "Hello there"
s2 = Singleton()
print(s1 is s2)
print(s2.booking)