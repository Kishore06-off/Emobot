class ShortTermMemory:
    def __init__(self, capacity=5):
        self.history = []
        self.capacity = capacity

    def add_interaction(self, text, deltas):
        self.history.append({'text': text, 'deltas': deltas})
        if len(self.history) > self.capacity:
            self.history.pop(0)

    def add_memory(self, memory_obj):
        self.history.append(memory_obj)
        if len(self.history) > self.capacity:
            self.history.pop(0)

    def get_recent_trend(self, emotion):
        return sum(item['deltas'].get(emotion, 0) for item in self.history)