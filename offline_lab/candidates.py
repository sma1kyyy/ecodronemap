"""Additional scene hints for manual review only."""
def bottle_hints(scene):
    return [obj for obj in scene if obj['class'] == 'bottle']
