"""Model locations used by the shared title encoder."""
from ieum.assets import MULTI as DEST, MODELS, install

def setup(online=False):
    install(*MODELS[0],online)
