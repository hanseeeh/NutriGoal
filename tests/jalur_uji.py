"""Jalur berkas data yang hanya dipakai pengujian.

Data ini tidak pernah dimuat saat aplikasi melayani pengguna, jadi letaknya
di dalam tests/ dan bukan di app/ maupun data/processed/.
"""

from __future__ import annotations

from pathlib import Path

DIR_DATA_UJI = Path(__file__).resolve().parent / "data"
PATH_CSV_DUMMY = DIR_DATA_UJI / "food_dummy.csv"
