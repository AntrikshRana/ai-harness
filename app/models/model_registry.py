class ModelRegistry:
    def __init__(self):
        self.registry = {}
        
    def add(self, name, model):
        self.registry[name] = model
        
    def get(self, name):
        try:
            return self.registry[name]
        except KeyError as exc:
            raise KeyError(f"Model '{name}' is not registered") from exc

    def get_available(self, name):
        model = self.get(name)
        return model if model.is_available() else None