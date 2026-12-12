"""In-memory session store shared by offline API tests and the transcript."""
class Store(dict):
    def ping(self):
        return True

    def setex(self, key, ttl, data):
        self[key] = data

    def exists(self, key):
        return int(key in self)

    def delete(self, key):
        return int(self.pop(key, None) is not None)
