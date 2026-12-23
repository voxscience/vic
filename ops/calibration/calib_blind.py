"""Blinding for the calibration (decision 0058): every ExoFOP look-up returns an empty target page, in this process and in
deep-check pool processes (call patch() in each). Known-object lists are filtered on disk by setup.py."""
EMPTY = ({}, "", [], [])
def _exofop(tic): return EMPTY
def patch():
    from vic import deep, publish
    deep.exofop = _exofop; publish.exofop = _exofop
def init():
    patch()
    from vic import deep
    deep._init()
