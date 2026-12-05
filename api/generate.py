"""Vercel function for /api/generate; routing lives in agent/server.py."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from agent.server import H


class handler(H):
    pass

